from dotenv import load_dotenv
import uvicorn

from am_dl_web.api.app import create_app
from am_dl_web.config import Settings
from am_dl_web.monitoring.logs import configure


def main():
    configure()
    load_dotenv('.env')
    settings = Settings.environment()
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, access_log=False, log_config=None,
                timeout_keep_alive=180)


if __name__ == '__main__':
    main()
