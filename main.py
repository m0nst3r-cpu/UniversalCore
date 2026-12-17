from core import Core


def main():
    core = Core()

    try:
        core.startup()
    finally:
        core.shutdown()


if __name__ == "__main__":
    main()