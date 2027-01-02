async def video_metadata(developer, catalog, storefront, video_id):
    rows = await catalog.music_video(storefront, video_id, await developer.get())
    if not rows:
        return None
    details = rows[0].get('attributes') or {}
    text = lambda name: details.get(name) or ''
    released = text('releaseDate')
    artwork = (details.get('artwork') or {}).get('url') or ''
    return {'title': text('name'), 'artist': text('artistName'),
            'artworkUrl': artwork.replace('{w}x{h}', '1400x1400', 1), 'releaseDate': released,
            'year': released[:4] if len(released) >= 4 else '', 'genre': ', '.join(details.get('genreNames') or [])}
