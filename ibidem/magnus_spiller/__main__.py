import logging

from ibidem.magnus_spiller.logging_setup import setup_logging


def main():
    setup_logging()
    logging.getLogger(__name__).info("magnus-spiller starting")
    print("Hello from magnus-spiller!")


if __name__ == "__main__":
    main()
