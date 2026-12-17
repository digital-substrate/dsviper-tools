from __future__ import annotations

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QDialog

from .ds_key_list_model import DSKeyListModel
from .ds_list_table_view import configure_list_table_view
from .ui_ds_documents_keys_dialog import Ui_DSDocumentsKeysDialog
from dsviper import AttachmentGetting, ValueKey, KeyNamer


class DSCommitDocumentsKeysDialog(QDialog, Ui_DSDocumentsKeysDialog):
    def __init__(self, keys: list[ValueKey], attachment_getting: AttachmentGetting, key_namer: KeyNamer, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setupUi(self)
        self._keys = keys
        self._attachment_getting = attachment_getting
        self._key_namer = key_namer
        self._model = DSKeyListModel(self)
        configure_list_table_view(self.w_tree_widget)
        self.w_tree_widget.setModel(self._model)

        self._configure_title()
        self._configure_ui()
        self._configure()
        self._setup_connections()

        self.setWindowIcon(QIcon(":/dsviper_components/images/app.png"))

    def selected_key(self) -> ValueKey | None:
        indexes = self.w_tree_widget.selectionModel().selectedRows()
        if len(indexes) == 0:
            return None

        return self._model.key_at(indexes[0].row())

    def _setup_connections(self):
        self.w_ok_button.clicked.connect(self.accept)
        self.w_cancel_button.clicked.connect(self.reject)

    def _configure_ui(self):
        self.w_tree_widget.setColumnWidth(0, 300)

    def _configure_title(self):
        title = "Select Key"

        if len(self._keys):
            title = f'Select {self._keys[0].type().representation()}'

        self.setWindowTitle(title)

    def _configure(self):
        self._model.reset(self._keys, self._attachment_getting, self._key_namer)
