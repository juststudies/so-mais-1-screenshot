import argparse
import os
import sys

from PyQt6.QtGui import QImage
from PyQt6.QtWidgets import QApplication

from .capture import CaptureError, capture
from .editor import EditorWindow

DEFAULT_SAVE_DIR = os.path.expanduser('~/Pictures')


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog='screenshot',
        description='Screenshot leve com edicao de tarjas (GNOME/Wayland)')
    parser.add_argument('--interactive', '-i', action='store_true',
                        help='usar o dialogo nativo do GNOME para escolher '
                             'tela/janela/area')
    parser.add_argument('--save-dir', default=DEFAULT_SAVE_DIR,
                        help='diretorio inicial do dialogo de salvar '
                             '(default: ~/Pictures)')
    args = parser.parse_args(argv)

    try:
        path = capture(interactive=args.interactive)
    except CaptureError as exc:
        print('screenshot: %s' % exc, file=sys.stderr)
        return 1
    if path is None:
        return 0

    app = QApplication(sys.argv)
    app.setApplicationName('screenshot')
    image = QImage(path)
    try:
        os.unlink(path)
    except OSError:
        pass
    if image.isNull():
        print('screenshot: nao foi possivel ler %s' % path, file=sys.stderr)
        return 1

    window = EditorWindow(image, os.path.expanduser(args.save_dir))
    window.showFullScreen()
    app.exec()
    return 0


if __name__ == '__main__':
    sys.exit(main())
