from config import AppConfig
from data_loader import KnowledgeRepository
from main_window import KnowledgeGraphApp


def main() -> None:
    repository = KnowledgeRepository(AppConfig.JSON_FILE)
    if not repository.load():
        return
    app = KnowledgeGraphApp(repository)
    app.run()


if __name__ == "__main__":
    main()
