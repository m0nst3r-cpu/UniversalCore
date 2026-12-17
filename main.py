from core import Core


def main():
    core = Core()

    try:
        core.run()
    except KeyboardInterrupt:
        core.logger.info("Получен сигнал Ctrl+C")
    finally:
        core.shutdown()


if __name__ == "__main__":
    main()
