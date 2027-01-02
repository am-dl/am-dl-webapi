# am-dl-webapi

The media service (API) for [am-dl](https://github.com/am-dl/am-dl). It uses the web APIs of Apple Music to prepare AAC, Dolby Atmos and music videos with your account.

## Needs

- Python 3.11 or newer
- `.env` with your `media-user-token` cookie and an optional `API_TOKEN` (see `.env.example`)
- Your own `.wvd` (Widevine) or `.prd` (PlayReady) file in `devices/`. AAC and Atmos need the `.wvd`, and 4K music videos need the `.prd`.

## Run

```sh
python -m venv .venv && . .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # then add your token to .env
python -m am_dl_web
```

The API runs at `http://127.0.0.1:8000`, and `/health` shows whether it is up. Before you put it online, set `API_TOKEN` and use the same token on the site. Otherwise, anyone who can reach it can use your API.

> [!WARNING]
> The endpoints used in the code are prone to 429 errors (too many requests) from Apple. If you host a big site, make sure you add your own request pacer.

## License

[GPL-3.0](LICENSE)

am-dl-webapi is an independent project and is not affiliated with, endorsed by, or sponsored by Apple Inc. Apple Music is a trademark of Apple Inc.
