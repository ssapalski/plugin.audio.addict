"""
    audioaddict.channels
    Functionality centered around channel presentation in Kodi.
"""

import xbmcgui
import xbmcplugin
from audioaddict.api import AudioAddictApi


def show_channels(addon, settings):
    add_channel_sort_methods(addon)
    add_channels_to_kodi_directory(addon, settings)


def add_channel_sort_methods(addon):
    sort_methods = [
        xbmcplugin.SORT_METHOD_LABEL,
    ]

    for sort_method in sort_methods:
        xbmcplugin.addSortMethod(addon.handle, sort_method)


def add_channels_to_kodi_directory(addon, settings):
    network = settings.get_network(addon.args['network_key'])
    channels = get_channels(network)

    # NOTE: deliberately no setContent() here. Estuary hides the icon/wall
    # (thumbnail) views for 'songs' content in the music navigation window,
    # leaving only the wide list. With no content set, the container content
    # is empty and the skin offers the full view set (list, icon wall, wall),
    # so users can switch to thumbnail views. Per-item artwork is still set
    # below, which is what those views render.

    for channel in channels:
        url_parameters = {
            'mode': 'play_stream',
            'network_key': network.key,
            'channel_key': channel.key
        }

        stream_url = addon.createUrl(url_parameters)
        list_item = create_list_item(channel, network, stream_url)

        xbmcplugin.addDirectoryItem(handle=addon.handle,
                                    url=stream_url,
                                    listitem=list_item,
                                    isFolder=False,
                                    totalItems=len(channels))

    xbmcplugin.endOfDirectory(handle=addon.handle, succeeded=True,
                              cacheToDisc=False)


def get_channels(network):
    api = AudioAddictApi(network.key)
    channels = api.channels()

    return channels


def create_list_item(channel, network, stream_url):
    list_item = xbmcgui.ListItem(label=channel.name)
    list_item.setPath(stream_url)
    list_item.setProperty('IsPlayable', 'true')
    # Explicit playlist-type hint. CPlayListPlayer::Play() classifies an item
    # via MUSIC::IsAudio()/VIDEO::IsVideo(); when both return false (e.g. an
    # item that arrived without its infotag/mimetype, as happens when playback
    # is initiated by an external client) it falls back to this property before
    # rejecting with "ListItem type must be audio or video type". 0 == music.
    list_item.setProperty('playlist_type_hint', '0')

    image_url = channel.image_default()
    if image_url:
        list_item.setArt({
            'thumb': image_url,
            'icon': image_url,
            'fanart': image_url,
        })

    # Attach an explicit audio mimetype. Kodi decides whether an item is
    # playable by calling MUSIC::IsAudio(), which recognises audio via the
    # mimetype, a music infotag, or a music file extension. Our stream URL
    # has no file extension and is only probed for its mimetype once playback
    # has already been authorised, so without this the item is rejected with
    # "ListItem type must be audio or video type" (e.g. when played through
    # the playlist player by a remote app or an external Player.Open call).
    list_item.setMimeType('audio/mpeg')

    tag = list_item.getMusicInfoTag()
    tag.setTitle(channel.name)
    tag.setArtist(network.display_name)

    return list_item
