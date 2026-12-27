from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import main


def test_find_mysql_tool_from_path():
    with patch("main.shutil.which", return_value="C:/mysql/bin/mysqldump.exe"):
        assert main.find_mysql_tool("mysqldump") == "C:/mysql/bin/mysqldump.exe"


def test_find_mysql_tool_not_found():
    with (
        patch("main.shutil.which", return_value=None),
        patch("main.os.path.exists", return_value=False),
    ):
        assert main.find_mysql_tool("nonexistent_tool") is None


def test_detect_role_admin():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = ("`role_admin`@`%`",)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    dummy = SimpleNamespace(conn=mock_conn, user="it_admin")
    level, label, title, _ = main.MainWindow.detect_role(dummy)

    assert level == "admin"
    assert label == "role_admin"
    assert "администратора" in title


def test_detect_role_tech():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = ("`role_tech`@`%`",)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    dummy = SimpleNamespace(conn=mock_conn, user="it_tech")
    level, label, _, _ = main.MainWindow.detect_role(dummy)

    assert level == "tech"
    assert label == "role_tech"


def test_detect_role_viewer():
    mock_cursor = MagicMock()
    mock_cursor.fetchone.return_value = ("`role_viewer`@`%`",)
    mock_conn = MagicMock()
    mock_conn.cursor.return_value = mock_cursor

    dummy = SimpleNamespace(conn=mock_conn, user="it_viewer")
    level, label, _, _ = main.MainWindow.detect_role(dummy)

    assert level == "viewer"
    assert label == "role_viewer"
