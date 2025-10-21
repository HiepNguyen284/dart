from PyQt5.QtWidgets import (
    QWidget, QLabel, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal
import threading
from ui.dart_board_view import DartBoardView

class ChallengeView(QWidget):
    update_players_signal = pyqtSignal(list)
    show_message_signal = pyqtSignal(str)
    challenge_signal = pyqtSignal(str)
    start_game_signal = pyqtSignal(dict)

    def __init__(self, username, client):
        super().__init__()
        self.username = username
        self.tcp_client = client

        self.setWindowTitle("Người chơi online")
        self.resize(600, 400)

        # GUI
        title = QLabel("Người chơi đang online")
        self.refresh_btn = QPushButton("🔄 Làm mới")
        self.refresh_btn.clicked.connect(self.fetch_online_players)

        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Tên", "Trạng thái", "Tổng điểm", "Thách đấu"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)

        top_layout = QHBoxLayout()
        top_layout.addWidget(title)
        top_layout.addStretch()
        top_layout.addWidget(self.refresh_btn)

        layout = QVBoxLayout()
        layout.addLayout(top_layout)
        layout.addWidget(self.table)
        self.setLayout(layout)

        # Signals
        self.update_players_signal.connect(self.update_table)
        self.show_message_signal.connect(self.show_message_in_ui)
        self.challenge_signal.connect(self.ask_challenge)
        self.start_game_signal.connect(self.start_game)

        # TCP Client callback
        self.tcp_client.on_message = self.on_message

        if not getattr(self.tcp_client, "is_connected", False):
            threading.Thread(target=self.tcp_client.connect, daemon=True).start()
        
        # Lấy danh sách người chơi online    
        self.fetch_online_players()

    def fetch_online_players(self):
        try:
            if getattr(self.tcp_client, "is_connected", False):
                self.tcp_client.send_object({
                    "command": "get_online_players",
                    "body": {"username": self.username}
                })
        except Exception as e:
            print("Lỗi khi gửi yêu cầu get_online_players:", e)
            self.show_message_signal.emit("Lỗi gửi yêu cầu lên server")

    # --- Xử lý message từ server ---
    def on_message(self, data: dict):
        try:
            cmd = data.get("command")
            if cmd == "online_players":
                self.update_players_signal.emit(data.get("users", []))

            elif cmd == "receive_challenge":
                self.challenge_signal.emit(data.get("body", {}).get("from", ""))

            elif cmd in ("server_response", "challenge_response"):
                self.show_message_signal.emit(data.get("body", {}).get("message", ""))

            elif cmd == "start_game":
                self.start_game_signal.emit(data.get("body", {}))

        except Exception as e:
            print("Lỗi khi xử lý on_message:", e)

    # --- Cập nhật bảng người chơi ---
    def update_table(self, players):
        self.table.setRowCount(len(players))
        for row, p in enumerate(players):
            username = p.get("username", "")
            status = "Đang chơi" if p.get("status") == "busy" else "Đang rảnh"
            score = str(p.get("score", 0))

            self.table.setItem(row, 0, QTableWidgetItem(username))
            self.table.setItem(row, 1, QTableWidgetItem(status))
            self.table.setItem(row, 2, QTableWidgetItem(score))

            btn = QPushButton("Thách đấu")
            btn.setEnabled(p.get("status") != "busy" and username != self.username)
            btn.clicked.connect(lambda _, name=username: self.send_challenge(name))
            self.table.setCellWidget(row, 3, btn)

    # --- Gửi lời thách đấu ---
    def send_challenge(self, opponent):
        try:
            if getattr(self.tcp_client, "is_connected", False):
                self.tcp_client.send_object({
                    "command": "challenge_player",
                    "body": {"from": self.username, "to": opponent}
                })
                self.show_message_signal.emit(f"Đã gửi lời thách đấu tới {opponent}")
        except Exception as e:
            print("Lỗi khi gửi challenge:", e)
            self.show_message_signal.emit("Gửi thách đấu thất bại")

    # --- Hiển thị thông báo tạm thời ---
    def show_message_in_ui(self, text: str, duration=1500):
        label = QLabel(text, self)
        label.setStyleSheet("""
            background-color: #0078D7;
            color: white;
            padding: 6px 10px;
            border-radius: 5px;
        """)
        label.setWindowFlags(Qt.ToolTip | Qt.FramelessWindowHint)
        label.adjustSize()
        top_right = self.mapToGlobal(self.rect().topRight())
        label.move(top_right.x() - label.width() - 20, top_right.y() + 20)
        label.show()
        label.setAttribute(Qt.WA_DeleteOnClose)
        from PyQt5.QtCore import QTimer
        QTimer.singleShot(duration, label.close)

    # --- Khi nhận lời thách đấu ---
    def ask_challenge(self, from_user: str):
        reply = QMessageBox.question(
            self,
            "Lời thách đấu",
            f"Bạn nhận được lời thách đấu từ {from_user}!\nBạn có muốn chấp nhận?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        accept = reply == QMessageBox.Yes
        try:
            if getattr(self.tcp_client, "is_connected", False):
                self.tcp_client.send_object({
                    "command": "challenge_response",
                    "body": {"from": self.username, "to": from_user, "accept": accept}
                })

                # Nếu đồng ý -> người được mời sẽ ném trước
                if accept:
                    self.tcp_client.send_object({
                        "command": "start_game",
                        "body": {
                            "player1": from_user,
                            "player2": self.username,
                            "first_turn": self.username
                        }
                    })
        except Exception as e:
            print("Lỗi khi phản hồi challenge:", e)

    # --- Bắt đầu trận đấu ---
    def start_game(self, info: dict):
        p1 = info.get("player1")
        p2 = info.get("player2")
        first_turn = info.get("first_turn")

        opponent = p2 if self.username == p1 else p1
        is_first = self.username == first_turn

        self.hide()
        self.dart_view = DartBoardView(self.tcp_client, self.username, opponent, is_first)
        self.dart_view.show()
