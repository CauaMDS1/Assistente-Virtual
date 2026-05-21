"""Ponto de entrada do pacote Jarvis."""

from jarvis.dependencies import checar_e_avisar
from jarvis.ui.app import App


def main():
    checar_e_avisar()
    app = App()
    app.run()


if __name__ == "__main__":
    main()
