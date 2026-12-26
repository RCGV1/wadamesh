// SPDX-License-Identifier: GPL-3.0-or-later
#include "UptimeClock.h"
#include "WadaMeshtasticBackend.h"
#include "WadaNodeActions.h"
#include "WadaStatus.h"
#include "mesh/Throttle.h"
#include "mesh/generated/meshtastic/portnums.pb.h"
#include "ui-touch/UITask.h"
#include <cstdio>
#include <cstring>
#include <memory>
#include <new>
#include <pb_decode.h>
#include <pb_encode.h>
extern UITask *wadaUi;

WadaMeshtasticBackend::PeerMetadata *WadaMeshtasticBackend::metadataFor(uint32_t number, bool create)
{
    PeerMetadata *free = nullptr;
    for (auto &entry : peerMetadata) {
        if (entry.node == number && number)
            return &entry;
        if (!free && (!entry.node || !nodeInfo(entry.node)))
            free = &entry;
    }
    if (!create || !number || !free)
        return nullptr;
    *free = {};
    free->node = number;
    return free;
}
bool WadaMeshtasticBackend::unheardOnCurrentLora(uint32_t number) const
{
    const auto *node = nodeInfo(number);
    return nodeSnapshotReady() && reportsHeardOnCurrentLora() && self && number != self && node && !node->via_mqtt &&
           !node->heard_on_current_lora;
}
bool WadaMeshtasticBackend::nodeKeyMismatch(uint32_t number) const
{
    if (number == self)
        return false;
    for (const auto &entry : peerMetadata)
        if (entry.node == number && entry.mismatch)
            return true;
    return nodeState.mismatch(number);
}
const char *WadaMeshtasticBackend::nodeFirmwareVersion(uint32_t number) const
{
    if (number == self)
        return metadataKnown ? metadataVersion : "";
    for (const auto &entry : peerMetadata)
        if (entry.node == number)
            return entry.version;
    return "";
}
bool WadaMeshtasticBackend::nodeSigned(uint32_t number) const
{
    const auto *node = nodeInfo(number);
    return node && node->has_xeddsa_signed;
}
bool WadaMeshtasticBackend::nodeEncrypted(uint32_t number) const
{
    const auto *node = nodeInfo(number);
    if (!node || !node->has_user || node->user.public_key.size != 32 || nodeKeyMismatch(number))
        return false;
    uint8_t any = 0;
    for (auto byte : node->user.public_key.bytes)
        any |= byte;
    return any;
}
wada::NodeSecurity WadaMeshtasticBackend::nodeSecurity(uint32_t number) const
{
    const auto *node = nodeInfo(number);
    return wada::resolveNodeSecurity(nodeKeyMismatch(number), number && number == self, node && node->is_key_manually_verified,
                                     nodeSigned(number), nodeEncrypted(number), nodeFirmwareVersion(number));
}
void WadaMeshtasticBackend::noteKeyMismatch(uint32_t number, const uint8_t trusted[32])
{
    if (!number || number == self)
        return;
    const bool already = nodeKeyMismatch(number);
    if (auto *entry = metadataFor(number))
        entry->mismatch = true;
    const bool saved = nodeState.markMismatch(number, trusted);
    nodeStateDirty = true;
    ++nodesRevision;
    if (!already && events)
        events->beTerminalLine(
            saved ? "Node public key differs; the stored key was kept"
                  : "Node public key differs; warning storage is full, so this warning may not survive a restart");
}
void WadaMeshtasticBackend::forgetNode(uint32_t number, bool forgetWarning, bool notify)
{
    for (size_t i = 0; i < nodeCount; ++i)
        if (nodes[i].num == number) {
            for (size_t j = i + 1; j < nodeCount; ++j) {
                nodes[j - 1] = nodes[j];
                snapshotNodeSeen[j - 1] = snapshotNodeSeen[j];
            }
            --nodeCount;
            nodes[nodeCount] = {};
            snapshotNodeSeen[nodeCount] = false;
            break;
        }
    for (auto &entry : peerMetadata)
        if (entry.node == number)
            entry = {};
    for (auto &status : statuses)
        if (status.node == number)
            status = {};
    if (forgetWarning && nodeState.forget(number)) {
        nodeStateDirty = true;
        saveNodeState(Time::getMillis(), true);
    }
    uint8_t key[32];
    nodeKey(number, key);
    if (notify && events)
        events->beContactRemoved(key);
    ++nodesRevision;
}
bool WadaMeshtasticBackend::removeUnheardNode(uint32_t number)
{
    const auto *node = nodeInfo(number);
    if (managed || !unheardOnCurrentLora(number) || !node || node->is_favorite || removalCount == removals.size())
        return false;
    for (unsigned i = 0; i < removalCount; ++i)
        if (removals[i] == number)
            return false;
    if (!removalCount) {
        removalLora = lora;
        snprintf(removalPrimary, sizeof removalPrimary, "%s", channels[primaryIndex()].settings.name);
        removalNext = 0;
    }
    removals[removalCount++] = number;
    return true;
}
void WadaMeshtasticBackend::nodeActions()
{
    if (removalActive)
        return;
    while (removalNext < removalCount) {
        const uint32_t number = removals[removalNext];
        if (!number) {
            ++removalNext;
            continue;
        }
        const auto *node = nodeInfo(number);
        if (managed || !unheardOnCurrentLora(number) || !node || node->is_favorite) {
            ++removalNext;
            if (wadaUi)
                wadaUi->onMeshtasticNodeRemoval(number, false, "Node kept; its state changed before removal");
            continue;
        }
        wada::UnheardRemoval request{};
        request.id = newId();
        request.node = number;
        request.self = self;
        request.lora = removalLora;
        snprintf(request.primaryName, sizeof request.primaryName, "%s", removalPrimary);
        if (!wada::queueUnheardRemoval(request))
            return;
        ++removalNext;
        removalActive = request.id;
        removalActiveNode = number;
        return;
    }
    removalCount = removalNext = 0;
}
void WadaMeshtasticBackend::cancelNodeRemovals(const char *reason)
{
    if (removalActive) {
        wada::cancelUnheardRemoval(removalActive);
        if (wadaUi)
            wadaUi->onMeshtasticNodeRemoval(removalActiveNode, false, reason);
        removalActive = removalActiveNode = 0;
    }
    while (removalNext < removalCount) {
        const uint32_t number = removals[removalNext++];
        if (number && wadaUi)
            wadaUi->onMeshtasticNodeRemoval(number, false, reason);
    }
    removalCount = removalNext = 0;
}
void WadaMeshtasticBackend::protectNodeRemoval(uint32_t number)
{
    if (removalActiveNode == number && wada::cancelUnheardRemoval(removalActive)) {
        removalActive = removalActiveNode = 0;
        if (wadaUi)
            wadaUi->onMeshtasticNodeRemoval(number, false, "Favorite kept");
    }
    for (unsigned i = removalNext; i < removalCount; ++i)
        if (removals[i] == number) {
            removals[i] = 0;
            if (wadaUi)
                wadaUi->onMeshtasticNodeRemoval(number, false, "Favorite kept");
        }
}
bool WadaMeshtasticBackend::nodeNotification(const meshtastic_ClientNotification &message)
{
    if (!message.has_reply_id || !removalActive || message.reply_id != removalActive)
        return false;
    bool known = false;
    for (unsigned i = 0; i <= unsigned(wada::NodeRemovalResult::Unavailable); ++i)
        known |= !strcmp(message.message, wada::nodeRemovalReason(wada::NodeRemovalResult(i)));
    if (!known)
        return false;
    const bool removed = !strcmp(message.message, wada::nodeRemovalReason(wada::NodeRemovalResult::Removed)) ||
                         !strcmp(message.message, wada::nodeRemovalReason(wada::NodeRemovalResult::Missing));
    const uint32_t number = removalActiveNode;
    removalActive = removalActiveNode = 0;
    if (removed)
        forgetNode(number, true);
    if (wadaUi)
        wadaUi->onMeshtasticNodeRemoval(number, removed, message.message);
    return true;
}
bool WadaMeshtasticBackend::requestNodeMetadata(uint32_t number, bool readLoRa)
{
    if (!configured || !number || number == UINT32_MAX)
        return false;
    if (number == self)
        return !readLoRa && metadataKnown;
    if (!canMessage(number))
        return false;
    const auto *node = nodeInfo(number);
    if (readLoRa && (owner.is_licensed || !node || node->user.public_key.size != 32))
        return false;
    MetadataRequest *slot = nullptr;
    for (auto &request : metadataRequests)
        if (!request.id) {
            slot = &request;
            break;
        }
    if (!slot)
        return false;
    meshtastic_AdminMessage admin{};
    if (readLoRa) {
        admin.which_payload_variant = meshtastic_AdminMessage_get_config_request_tag;
        admin.get_config_request = meshtastic_AdminMessage_ConfigType_LORA_CONFIG;
    } else {
        admin.which_payload_variant = meshtastic_AdminMessage_get_device_metadata_request_tag;
        admin.get_device_metadata_request = true;
    }
    uint8_t encoded[meshtastic_AdminMessage_size];
    auto stream = pb_ostream_from_buffer(encoded, sizeof encoded);
    if (!pb_encode(&stream, meshtastic_AdminMessage_fields, &admin))
        return false;
    const uint32_t id = sendData(number, primaryIndex(), meshtastic_PortNum_ADMIN_APP, encoded, stream.bytes_written, true, true);
    if (!id)
        return false;
    *slot = {};
    slot->id = id;
    slot->node = number;
    slot->started = Time::getMillis();
    slot->readLoRa = readLoRa;
    if (node && node->user.public_key.size == 32)
        memcpy(slot->key, node->user.public_key.bytes, 32);
    return true;
}
bool WadaMeshtasticBackend::nodeAdmin(const meshtastic_MeshPacket &packet)
{
    if (packet.to != self || !packet.decoded.request_id)
        return false;
    if (edit.id && packet.decoded.request_id == edit.id)
        return remoteReply(packet);
    for (auto &request : metadataRequests)
        if (request.id == packet.decoded.request_id && request.node == packet.from) {
            if ((request.readLoRa || !owner.is_licensed) &&
                (!packet.pki_encrypted || packet.public_key.size != 32 || memcmp(packet.public_key.bytes, request.key, 32)))
                return false;
            meshtastic_AdminMessage admin{};
            auto stream = pb_istream_from_buffer(packet.decoded.payload.bytes, packet.decoded.payload.size);
            if (!pb_decode(&stream, meshtastic_AdminMessage_fields, &admin))
                return false;
            if (request.readLoRa) {
                if (admin.which_payload_variant != meshtastic_AdminMessage_get_config_response_tag ||
                    admin.get_config_response.which_payload_variant != meshtastic_Config_lora_tag)
                    return false;
                const auto &radio = admin.get_config_response.payload_variant.lora;
                char message[120];
                snprintf(message, sizeof message, "!%08x: %s / %s, hops %u", unsigned(packet.from),
                         wada::regionName(radio.region), radio.use_preset ? wada::presetName(radio.modem_preset) : "custom",
                         unsigned(radio.hop_limit));
                request = {};
                if (events)
                    events->beTerminalLine(message);
                if (wadaUi)
                    wadaUi->showAlert(message, 6000);
                return true;
            }
            if (admin.which_payload_variant != meshtastic_AdminMessage_get_device_metadata_response_tag)
                return false;
            if (auto *entry = metadataFor(packet.from)) {
                snprintf(entry->version, sizeof entry->version, "%s", admin.get_device_metadata_response.firmware_version);
                ++nodesRevision;
            }
            request = {};
            if (wadaUi)
                wadaUi->showAlert("Device information received", 2000);
            return true;
        }
    return false;
}
void WadaMeshtasticBackend::nodeRequestFailure(uint32_t id, const char *reason)
{
    if (id && id == edit.id)
        remoteResult(reason);
    for (auto &request : metadataRequests)
        if (id && request.id == id) {
            char message[200];
            snprintf(message, sizeof message, "%s request failed: %s", request.readLoRa ? "Remote LoRa" : "Device information", reason);
            request = {};
            if (events)
                events->beTerminalLine(message);
            if (wadaUi)
                wadaUi->showAlert(message, 3500);
        }
}
void WadaMeshtasticBackend::loadNodeState()
{
    std::unique_ptr<uint8_t[]> bytes(new (std::nothrow) uint8_t[wada::NodeState::MaxBytes]);
    std::unique_ptr<wada::NodeState> candidate(new (std::nothrow) wada::NodeState);
    if (!bytes || !candidate)
        return;
    bool have = false;
    for (unsigned slot = 0; slot < 2; ++slot) {
        const size_t size = wadaNodeStateRead(slot, bytes.get(), wada::NodeState::MaxBytes);
        uint32_t own, generation;
        if (candidate->restore(bytes.get(), size, own, generation) && (!have || int32_t(generation - nodeStateGeneration) > 0)) {
            nodeState = *candidate;
            nodeStateSelf = own;
            nodeStateGeneration = generation;
            nodeStateSlot = slot;
            have = true;
        }
    }
}
void WadaMeshtasticBackend::saveNodeState(uint32_t now, bool force)
{
    if (!self || !nodeStateDirty || (!force && lastNodeStateSave && !Throttle::hasElapsed(lastNodeStateSave, 1000)))
        return;
    lastNodeStateSave = now ? now : 1;
    std::unique_ptr<uint8_t[]> bytes(new (std::nothrow) uint8_t[wada::NodeState::MaxBytes]);
    if (!bytes)
        return;
    const size_t size = nodeState.encode(bytes.get(), wada::NodeState::MaxBytes, self, nodeStateGeneration + 1);
    if (size && wadaNodeStateWrite(1 - nodeStateSlot, bytes.get(), size)) {
        ++nodeStateGeneration;
        nodeStateSlot = 1 - nodeStateSlot;
        nodeStateDirty = false;
    } else if (events)
        events->beTerminalLine("Node security warnings could not be saved; check UI storage");
}

void WadaMeshtasticBackend::explicitRemovalFailure(uint32_t id, const char *reason)
{
    for (auto &request : explicitRemovals)
        if (request.id && request.id == id) {
            request = {};
            char message[220];
            snprintf(message, sizeof message, "Node removal not confirmed: %s", reason);
            if (events)
                events->beTerminalLine(message);
            if (wadaUi)
                wadaUi->showAlert(message, 3500);
        }
}
void WadaMeshtasticBackend::cancelExplicitRemovals(const char *reason)
{
    for (auto &request : explicitRemovals)
        if (request.id)
            explicitRemovalFailure(request.id, reason);
}
bool WadaMeshtasticBackend::confirmExplicitRemoval(uint32_t number)
{
    bool explicitRequest = false;
    for (auto &request : explicitRemovals)
        if (request.id && request.node == number) {
            request = {};
            explicitRequest = true;
        }
    return explicitRequest;
}
void WadaMeshtasticBackend::finishExplicitRemovals()
{
    for (auto &request : explicitRemovals)
        if (request.id) {
            if (!nodeInfo(request.node)) {
                const uint32_t number = request.node;
                request = {};
                forgetNode(number, true, false);
            } else if (request.acknowledged) {
                explicitRemovalFailure(request.id, "The node is still present after refreshing");
            }
        }
}
void WadaMeshtasticBackend::traceFailure(uint32_t id, const char *reason)
{
    if (!traceId || traceId != id)
        return;
    traceId = 0;
    char message[220];
    snprintf(message, sizeof message, "Traceroute request failed: %s", reason);
    if (events)
        events->beTerminalLine(message);
    if (wadaUi)
        wadaUi->onMeshtasticTrace(message);
}

// One edit at a time. The remote firmware authorizes the read and supplies
// the short-lived session passkey. Never expose it in the UI or history.
bool WadaMeshtasticBackend::remotePeerValid() const
{
    const auto *n = nodeInfo(edit.node);
    return configured && !managed && !owner.is_licensed && n && canMessage(edit.node) &&
           !nodeKeyMismatch(edit.node) && n->user.public_key.size == 32 &&
           !memcmp(n->user.public_key.bytes, edit.key, 32);
}

bool WadaMeshtasticBackend::remoteReady(uint32_t node) const
{
    return edit.phase == EditPhase::Ready && node == edit.node && remotePeerValid() &&
           !Throttle::hasElapsed(edit.started, 120000);
}

void WadaMeshtasticBackend::cancelRemoteEdit()
{
    if (edit.phase == EditPhase::Ready || edit.phase == EditPhase::Reading)
        edit = {};
}

void WadaMeshtasticBackend::remoteResult(const char *message)
{
    char line[160];
    snprintf(line, sizeof line, "!%08x: %s", unsigned(edit.node), message);
    edit = {};
    if (events)
        events->beTerminalLine(line);
    if (wadaUi)
        wadaUi->showAlert(line, 5500);
}

void WadaMeshtasticBackend::remoteTick()
{
    if (edit.phase == EditPhase::Idle)
        return;
    if (!remotePeerValid())
        remoteResult("Remote session closed. Check node identity and reconnect.");
    else if (Throttle::hasElapsed(edit.started, 120000))
        remoteResult(edit.phase == EditPhase::Ready ? "Edit expired. Read again." : "No remote confirmation. Read again.");
}

bool WadaMeshtasticBackend::beginRemoteEdit(uint32_t node, RemoteKind kind, unsigned slot)
{
    const auto *peer = nodeInfo(node);
    if (slot >= 8 || !peer || edit.phase != EditPhase::Idle || peer->user.public_key.size != 32)
        return false;
    edit.node = node;
    edit.kind = kind;
    edit.channel.index = slot;
    memcpy(edit.key, peer->user.public_key.bytes, 32);
    if (sendRemote(EditPhase::Reading))
        return true;
    edit = {};
    return false;
}

bool WadaMeshtasticBackend::sendRemote(EditPhase phase)
{
    if (!remotePeerValid())
        return false;
    meshtastic_AdminMessage a{};
    const bool write = phase == EditPhase::Writing;
    if (write) {
        a.session_passkey = edit.session;
        if (edit.kind == RemoteKind::Channel) {
            a.which_payload_variant = meshtastic_AdminMessage_set_channel_tag;
            a.set_channel = edit.channel;
        } else if (edit.kind == RemoteKind::AdminKeys) {
            a.which_payload_variant = meshtastic_AdminMessage_set_config_tag;
            a.set_config.which_payload_variant = meshtastic_Config_security_tag;
            a.set_config.payload_variant.security = edit.security;
        } else if (remoteNames()) {
            a.which_payload_variant = meshtastic_AdminMessage_set_owner_tag;
            a.set_owner = edit.user;
        } else {
            a.which_payload_variant = meshtastic_AdminMessage_set_config_tag;
            a.set_config.which_payload_variant = meshtastic_Config_lora_tag;
            a.set_config.payload_variant.lora = edit.radio;
        }
    } else if (edit.kind == RemoteKind::Channel) {
        a.which_payload_variant = meshtastic_AdminMessage_get_channel_request_tag;
        a.get_channel_request = edit.channel.index + 1; // GET is one-based, SET is zero-based.
    } else if (edit.kind == RemoteKind::AdminKeys) {
        a.which_payload_variant = meshtastic_AdminMessage_get_config_request_tag;
        a.get_config_request = meshtastic_AdminMessage_ConfigType_SECURITY_CONFIG;
    } else if (remoteNames()) {
        a.which_payload_variant = meshtastic_AdminMessage_get_owner_request_tag;
        a.get_owner_request = true;
    } else {
        a.which_payload_variant = meshtastic_AdminMessage_get_config_request_tag;
        a.get_config_request = meshtastic_AdminMessage_ConfigType_LORA_CONFIG;
    }
    uint8_t bytes[233];
    auto stream = pb_ostream_from_buffer(bytes, sizeof bytes);
    if (!pb_encode(&stream, meshtastic_AdminMessage_fields, &a))
        return false;
    const auto id = sendData(edit.node, primaryIndex(), meshtastic_PortNum_ADMIN_APP, bytes, stream.bytes_written,
                             true, !write, 0, edit.key);
    if (!id)
        return false;
    edit.id = id;
    edit.phase = phase;
    edit.started = Time::getMillis();
    edit.session = {};
    return true;
}

bool WadaMeshtasticBackend::remoteReply(const meshtastic_MeshPacket &p)
{
    if ((edit.phase != EditPhase::Reading && edit.phase != EditPhase::Verify) || p.from != edit.node ||
        !remotePeerValid() || !p.pki_encrypted || p.public_key.size != 32 || memcmp(p.public_key.bytes, edit.key, 32))
        return false;
    meshtastic_AdminMessage a{};
    auto stream = pb_istream_from_buffer(p.decoded.payload.bytes, p.decoded.payload.size);
    if (!pb_decode(&stream, meshtastic_AdminMessage_fields, &a))
        return false;
    bool matches;
    if (edit.kind == RemoteKind::Channel) {
        if (a.which_payload_variant != meshtastic_AdminMessage_get_channel_response_tag ||
            a.get_channel_response.index != edit.channel.index)
            return false;
        const auto &v = a.get_channel_response;
        const auto &x = v.settings;
        const auto &y = edit.channel.settings;
        matches = v.role == edit.channel.role && !strcmp(x.name, y.name) && x.psk.size == y.psk.size &&
                  !memcmp(x.psk.bytes, y.psk.bytes, y.psk.size) && x.uplink_enabled == y.uplink_enabled &&
                  x.downlink_enabled == y.downlink_enabled &&
                  x.module_settings.position_precision == y.module_settings.position_precision &&
                  x.module_settings.is_muted == y.module_settings.is_muted;
        edit.channel = v;
    } else if (edit.kind == RemoteKind::AdminKeys) {
        if (a.which_payload_variant != meshtastic_AdminMessage_get_config_response_tag ||
            a.get_config_response.which_payload_variant != meshtastic_Config_security_tag)
            return false;
        auto &v = a.get_config_response.payload_variant.security;
        v.private_key = {};
        if (v.public_key.size != 32 || memcmp(v.public_key.bytes, edit.key, 32)) {
            remoteResult("Remote identity differs. Check the node.");
            return true;
        }
        matches = v.admin_key_count == edit.security.admin_key_count;
        for (unsigned i = 0; matches && i < v.admin_key_count; ++i)
            matches = v.admin_key[i].size == 32 && !memcmp(v.admin_key[i].bytes, edit.security.admin_key[i].bytes, 32);
        edit.security = v;
    } else if (remoteNames()) {
        if (a.which_payload_variant != meshtastic_AdminMessage_get_owner_response_tag)
            return false;
        const auto &v = a.get_owner_response;
        matches = !strcmp(edit.user.long_name, v.long_name) && !strcmp(edit.user.short_name, v.short_name);
        edit.user = v;
    } else {
        if (a.which_payload_variant != meshtastic_AdminMessage_get_config_response_tag ||
            a.get_config_response.which_payload_variant != meshtastic_Config_lora_tag)
            return false;
        const auto &v = a.get_config_response.payload_variant.lora;
        matches = edit.radio.region == v.region && edit.radio.modem_preset == v.modem_preset &&
                  edit.radio.use_preset == v.use_preset && edit.radio.hop_limit == v.hop_limit &&
                  edit.radio.tx_power == v.tx_power && edit.radio.channel_num == v.channel_num;
        edit.radio = v;
    }
    if (edit.phase == EditPhase::Verify)
        remoteResult(matches ? "Remote settings confirmed" : "Remote values differ. Read again.");
    else if (a.session_passkey.size != 8)
        remoteResult("No admin session. Cannot edit.");
    else {
        edit.session = a.session_passkey;
        edit.phase = EditPhase::Ready;
        edit.id = 0;
    }
    return true;
}

bool WadaMeshtasticBackend::saveRemoteNames(uint32_t node, const char *longName, const char *shortName)
{
    if (!remoteReady(node) || !remoteNames() || !wada::statusVisible(longName) || !wada::statusVisible(shortName) ||
        !wada::statusText(longName, 24, true) || !wada::statusText(shortName, 4, true))
        return false;
    strcpy(edit.user.long_name, longName);
    strcpy(edit.user.short_name, shortName);
    return sendRemote(EditPhase::Writing);
}

bool WadaMeshtasticBackend::saveRemoteRadio(uint32_t node, const meshtastic_Config_LoRaConfig &radio)
{
    if (!remoteReady(node) || edit.kind != RemoteKind::Radio || radio.hop_limit > 7 || radio.tx_power < -9 || radio.tx_power > 30 ||
        radio.channel_num > 65535 || !wada::supportedRegion(radio.region) ||
        (radio.region != edit.radio.region && regionLicensedOnly(radio.region)) ||
        (radio.use_preset && !validPreset(radio.region, radio.modem_preset)))
        return false;
    edit.radio = radio;
    return sendRemote(EditPhase::Writing);
}

bool WadaMeshtasticBackend::saveRemoteChannel(uint32_t node, const meshtastic_Channel &channel)
{
    if (!remoteReady(node) || edit.kind != RemoteKind::Channel || channel.index != edit.channel.index ||
        !wada::statusText(channel.settings.name, 11, true) || channel.settings.module_settings.position_precision > 32 ||
        (edit.channel.role == meshtastic_Channel_Role_PRIMARY) != (channel.role == meshtastic_Channel_Role_PRIMARY))
        return false;
    const auto previous = edit.channel;
    edit.channel = channel;
    if (sendRemote(EditPhase::Writing))
        return true;
    edit.channel = previous;
    return false;
}

bool WadaMeshtasticBackend::saveRemoteKeys(uint32_t node, const char *const keys[3])
{
    if (!remoteReady(node) || edit.kind != RemoteKind::AdminKeys || owner.public_key.size != 32)
        return false;
    auto security = edit.security;
    security.admin_key_count = 0;
    bool retainsAccess = false;
    for (unsigned i = 0; i < 3; ++i) {
        if (!keys[i][0])
            continue;
        meshtastic_ChannelSettings_psk_t parsed{};
        if (!wada::channelKey(keys[i], strlen(keys[i]) != 64, parsed) || parsed.size != 32)
            return false;
        uint8_t any = 0;
        for (auto byte : parsed.bytes)
            any |= byte;
        if (!any || !memcmp(parsed.bytes, edit.key, 32))
            return false;
        for (unsigned j = 0; j < security.admin_key_count; ++j)
            if (!memcmp(security.admin_key[j].bytes, parsed.bytes, 32))
                return false;
        auto &key = security.admin_key[security.admin_key_count++];
        key.size = 32;
        memcpy(key.bytes, parsed.bytes, 32);
        retainsAccess |= !memcmp(owner.public_key.bytes, parsed.bytes, 32);
    }
    if (!retainsAccess)
        return false;
    const auto previous = edit.security;
    edit.security = security;
    if (sendRemote(EditPhase::Writing))
        return true;
    edit.security = previous;
    return false;
}
