"""
    audioaddict.play
    Functionality triggered if the user starts/plays a channel.
"""

import urllib.parse
import requests
import xbmc
import xbmcplugin

from audioaddict.api import AudioAddictApi
from audioaddict.channels import create_list_item
from audioaddict.exceptions import NoStreamingServerOnlineError


def play_stream(addon, settings):
    network_key = addon.args['network_key']
    channel_key = addon.args['channel_key']

    network = settings.get_network(network_key)

    listen_key = addon.getSetting('listen_key')
    quality_key = addon.getSetting('quality')
    stream_key = network.get_stream_key(quality_key)

    api = AudioAddictApi(network_key)
    playlist = api.playlist(stream_key, channel_key, listen_key)
    channel = api.channel_by_key(channel_key)

    # Use the plain channel URL. The streaming server serves audio/mpeg
    # (HTTP 206) without any User-Agent/Referer headers, so the
    # "|User-Agent=...&Referer=..." pipe suffix is unnecessary and is dropped
    # to keep the resolved item's path a clean URL (matching the reference
    # behaviour and avoiding the pipe interfering with media-type detection).
    stream_url = get_valid_channel_url(playlist)

    list_item = create_list_item(channel, network, stream_url)

    if addon.handle <= 0:
        # Started by an external client (e.g. a remote app via Player.Open
        # or RunPlugin) with no valid plugin handle: play directly.
        xbmc.Player().play(stream_url, list_item)
        return

    xbmcplugin.setResolvedUrl(addon.handle, True, list_item)


def get_valid_channel_url(playlist):
    for channel_url in playlist:
        parsed_url = urllib.parse.urlparse(channel_url)
        if server_online(parsed_url.netloc):
            return channel_url

    raise NoStreamingServerOnlineError()


def server_online(domain):
    try:
        response = requests.get("http://%s" % domain,
                                stream=True,
                                timeout=5)
        response.close()
    except requests.exceptions.RequestException:
        return False

    return True
