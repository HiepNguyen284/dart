import math
import random
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QMessageBox, QSizePolicy
)
from PyQt5.QtCore import Qt, pyqtSignal, QTimer, QRectF, QPointF
from PyQt5.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF

# --- Widget tùy chỉnh để vẽ và tương tác với bảng phi tiêu ---
class DartBoardWidget(QWidget):
    # Tín hiệu được phát ra khi người dùng nhấp vào bảng, kèm theo điểm số
    throw_made_signal = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rotation_angle = 0
        self.setMinimumSize(400, 400)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet("background-color: #f0f0f0; border: 2px solid #333; borderint(-radius): 5px;")
        
        # Vị trí chấm đỏ (tọa độ theo hệ tọa độ *chưa xoay* của bảng, tính từ tâm)
        # None nghĩa là chưa có chấm hiển thị
        self.hit_point = None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        side = min(rect.width(), rect.height())
        center_x, center_y = rect.width() / 2, rect.height() / 2
        radius = side / 2 - 20

        # Dịch gốc tọa độ đến tâm và xoay bảng
        painter.translate(center_x, center_y)
        painter.rotate(self.rotation_angle)

        num_segments = 10
        angle_per_segment = 360 / num_segments

        # Vẽ nền bảng
        painter.setPen(QPen(Qt.black, 2))
        painter.drawEllipse(int(-radius), int(-radius), int(radius * 2), int(radius * 2))

        # Vẽ các vùng xen kẽ
        for i in range(num_segments):
            start_angle = i * angle_per_segment * 16
            span_angle = angle_per_segment * 16

            # Xen kẽ màu cho từng vùng
            if i % 2 == 0:
                color = QColor("#aafaaa")  # xanh nhạt
            else:
                color = QColor("#55ff55")  # xanh đậm hơn

            painter.setBrush(QBrush(color))
            painter.setPen(QPen(Qt.black, 1))
            painter.drawPie(
                int(int(-radius)), int(int(-radius)),
                int(radius * 2), int(radius * 2),
                int(start_angle), int(span_angle)
            )

        # Vẽ các đường chia vùng
        painter.setPen(QPen(Qt.black, 2))
        for i in range(num_segments):
            angle_rad = math.radians(i * angle_per_segment)
            x = radius * math.cos(angle_rad)
            y = radius * math.sin(angle_rad)
            painter.drawLine(0, 0, int(x), int(y))

        # Vẽ chữ số quanh vòng tròn (hướng ra ngoài, không bị nghiêng)
        painter.setFont(QFont("Arial", 14, QFont.Bold))
        for i in range(num_segments):
            score = str(i * 10)
            angle_deg = i * angle_per_segment + angle_per_segment / 2
            angle_rad = math.radians(angle_deg)
            text_radius = radius - 25
            x = text_radius * math.cos(angle_rad)
            y = text_radius * math.sin(angle_rad)

            painter.save()
            painter.translate(x, y)
            painter.rotate(angle_deg + 90)  # căn chữ theo hướng vòng tròn
            painter.drawText(-10, 5, score)
            painter.restore()
            
        # --- VẼ chấm đỏ nếu có (vẽ sau cùng để nằm trên các vùng) ---
        if self.hit_point is not None:
            # hit_point lưu là QPointF(x, y) tính từ tâm *trước khi xoay bảng* (đã biến đổi inverse khi click)
            painter.setBrush(QBrush(Qt.red))
            painter.setPen(Qt.NoPen)
            r = 6  # bán kính chấm đỏ
            painter.drawEllipse(self.hit_point, r, r)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # Tính toán khoảng cách và góc click so với tâm
            center = QPointF(self.width() / 2, self.height() / 2)
            click_pos = QPointF(event.x(), event.y())
            dx = click_pos.x() - center.x()
            dy = click_pos.y() - center.y()
            
            distance_from_center = math.sqrt(dx**2 + dy**2)
            
            # Xác định bán kính tối đa của bảng
            side = min(self.width(), self.height())
            max_radius = side / 2 - 20

            # --- Tính điểm dựa trên khoảng cách ---
            # 1. Kiểm tra Bullseye
            if distance_from_center < max_radius * 0.05:
                score = 50
                self.throw_made_signal.emit(score)
                return

            # 2. Kiểm tra xem có trượt không
            if distance_from_center > max_radius * 0.9:
                self.throw_made_signal.emit(0) # Trượt
                return

            # 3. Xác định vùng điểm (segment) dựa trên góc
            angle_rad = math.atan2(dy, dx)
            angle_deg = math.degrees(angle_rad)
            normalized_angle = (angle_deg - self.rotation_angle) % 360
            segment = int(normalized_angle / 36)
            base_score = 100 - segment * 10
            
            # 4. Áp dụng hệ số điểm dựa trên vòng
            if distance_from_center < max_radius * 0.8:
                # Vòng Single (trong và ngoài)
                score = base_score
            else:
                # Vòng Double
                score = base_score * 2
            
            # Lưu vị trí chấm (biến đổi sang hệ toạ độ của bảng trước khi xoay)
            self._store_hit_point(dx, dy)
            self.throw_made_signal.emit(score)
            
    def _store_hit_point(self, dx, dy):
        """
        Lưu hit_point sao cho khi paintEvent thực hiện translate->rotate(self.rotation_angle)
        thì vị trí chấm sẽ nằm đúng vị trí người click trên màn hình.

        Ta phải biến đổi tọa độ (dx, dy) bằng cách *xoay ngược* -rotation_angle trước khi lưu.
        """
        theta = math.radians(-self.rotation_angle)
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)

        x_local = dx * cos_t - dy * sin_t
        y_local = dx * sin_t + dy * cos_t

        # Lưu dưới dạng QPointF (tính từ tâm, đồng bộ với hệ tọa độ khi vẽ sau translate+rotate)
        self.hit_point = QPointF(x_local, y_local)
        self.update()

        # Tự động ẩn chấm đỏ sau 2 giây
        QTimer.singleShot(2000, self.clear_hit_point)

    def clear_hit_point(self):
        self.hit_point = None
        self.update()

    def rotate(self, angle):
        self.rotation_angle = (self.rotation_angle + angle) % 360
        self.update()

# --- Lớp giao diện chính của trò chơi ---
class DartBoardView(QWidget):
    # Tín hiệu để thông báo cho cửa sổ cha (ChallengeView) biết khi trò chơi kết thúc
    game_ended_signal = pyqtSignal()

    def __init__(self, client, username, opponent, is_first):
        super().__init__()
        self.tcp_client = client
        self.username = username
        self.opponent = opponent
        self.is_my_turn = is_first
        
        self.setWindowTitle(f"Trận đấu: {self.username} vs {self.opponent}")
        self.resize(900, 600)

        # Trạng thái trò chơi
        self.scores = {self.username: 0, self.opponent: 0}
        self.throw_history = []
        self.rounds_played = 0
        self.max_rounds = 3
        
        # Timer cho lượt chơi
        self.turn_timer = QTimer()
        self.turn_timer.timeout.connect(self.on_time_out)
        self.time_left = 30

        self.setup_ui()
        self.connect_signals()
        
        # Cập nhật lại callback cho client để nhận message từ server
        self.tcp_client.on_message = self.on_message
        
        # Bắt đầu lượt đầu tiên
        self.update_turn_status()

    def setup_ui(self):
        main_layout = QHBoxLayout()

        # Bảng phi tiêu bên trái
        self.dart_board = DartBoardWidget()
        main_layout.addWidget(self.dart_board, 3)

        # Bảng thông tin bên phải
        right_panel_layout = QVBoxLayout()
        
        # Tiêu đề
        title = QLabel("BẢNG ĐIỂM")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20px; font-weight: bold; padding: 10px;")
        right_panel_layout.addWidget(title)

        # Điểm số người chơi
        self.player1_label = QLabel(f"{self.username}: 0")
        self.player1_label.setStyleSheet("font-size: 16px; padding: 5px; background-color: #e0f0ff;")
        right_panel_layout.addWidget(self.player1_label)

        self.player2_label = QLabel(f"{self.opponent}: 0")
        self.player2_label.setStyleSheet("font-size: 16px; padding: 5px; background-color: #fff0e0;")
        right_panel_layout.addWidget(self.player2_label)
        
        # Hiển thị lượt chơi
        self.turn_label = QLabel("Lượt của bạn")
        self.turn_label.setAlignment(Qt.AlignCenter)
        self.turn_label.setStyleSheet("font-size: 16px; font-weight: bold; color: blue; padding: 10px;")
        right_panel_layout.addWidget(self.turn_label)

        # Timer
        self.timer_label = QLabel("Thời gian còn lại: 30s")
        self.timer_label.setAlignment(Qt.AlignCenter)
        right_panel_layout.addWidget(self.timer_label)

        # Lịch sử ném
        right_panel_layout.addWidget(QLabel("Lịch sử ném:"))
        self.history_list = QListWidget()
        right_panel_layout.addWidget(self.history_list)

        # Các nút điều khiển
        self.throw_btn = QPushButton("Ném phi tiêu")
        self.throw_btn.clicked.connect(self.on_throw_button_click)
        self.throw_btn.setEnabled(False) # Sẽ được bật khi đến lượt

        self.rotate_btn = QPushButton("Quay bảng (90°)")
        self.rotate_btn.clicked.connect(self.rotate_board)
        self.rotate_btn.setEnabled(False) # Sẽ được bật khi không phải lượt của mình

        self.quit_btn = QPushButton("Thoát")
        self.quit_btn.clicked.connect(self.quit_game)
        
        right_panel_layout.addWidget(self.throw_btn)
        right_panel_layout.addWidget(self.rotate_btn)
        right_panel_layout.addStretch()
        right_panel_layout.addWidget(self.quit_btn)

        main_layout.addLayout(right_panel_layout, 1)
        self.setLayout(main_layout)

    def connect_signals(self):
        self.dart_board.throw_made_signal.connect(self.send_throw_to_server)

    def update_turn_status(self):
        if self.is_my_turn:
            self.turn_label.setText(f"Lượt của bạn")
            self.throw_btn.setEnabled(True)
            self.rotate_btn.setEnabled(False)
            self.start_turn_timer()
        else:
            self.turn_label.setText(f"Lượt của {self.opponent}")
            self.throw_btn.setEnabled(False)
            self.rotate_btn.setEnabled(True)
            self.stop_turn_timer()
            self.timer_label.setText("Đợi đối thủ...")

    def start_turn_timer(self):
        self.time_left = 30
        self.timer_label.setText(f"Thời gian còn lại: {self.time_left}s")
        self.turn_timer.start(1000) # 1 giây

    def stop_turn_timer(self):
        self.turn_timer.stop()

    def on_time_out(self):
        self.time_left -= 1
        self.timer_label.setText(f"Thời gian còn lại: {self.time_left}s")
        if self.time_left <= 0:
            self.stop_turn_timer()
            self.send_throw_to_server(0) # Gửi điểm 0 nếu hết giờ
            self.add_to_history(f"{self.username} hết giờ! (0 điểm)")

    def on_throw_button_click(self):
        # Nút này chỉ để hướng dẫn, tương tác thực sự là click vào bảng
        QMessageBox.information(self, "Ném phi tiêu", "Vui lòng nhấp vào vùng điểm trên bảng phi tiêu để ném.")

    def send_throw_to_server(self, score):
        if not self.is_my_turn:
            return

        self.stop_turn_timer()
        self.throw_btn.setEnabled(False) # Ngăn chặn ném nhiều lần trong 1 lượt
        
        try:
            self.tcp_client.send_object({
                "command": "player_throw",
                "body": {
                    "player": self.username,
                    "score": score,
                    "history_entry": f"{self.username} ném được {score} điểm",
                    "opponent": self.opponent
                }
            })
        except Exception as e:
            print(f"Lỗi khi gửi điểm: {e}")
            # Có thể cho phép ném lại nếu lỗi mạng
            self.throw_btn.setEnabled(True)
            self.start_turn_timer()

    def rotate_board(self):
        if self.is_my_turn:
            return
        
        rotation_angle = 90
        
        try:
            self.tcp_client.send_object({
                "command": "rotate_board",
                "body": {"angle": rotation_angle, "opponent": self.opponent}
            })
        except Exception as e:
            print(f"Lỗi khi gửi góc xoay: {e}")

    def add_to_history(self, text):
        self.throw_history.append(text)
        self.history_list.addItem(text)
        self.history_list.scrollToBottom()

    def update_scores(self, player, new_score):
        self.scores[player] = new_score
        if player == self.username:
            self.player1_label.setText(f"{self.username}: {new_score}")
        else:
            self.player2_label.setText(f"{self.opponent}: {new_score}")

    # --- Xử lý message từ server ---
    def on_message(self, data: dict):
        cmd = data.get("command")
        body = data.get("body", {})

        if cmd == "game_update":
            # Cập nhật điểm số từ server
            self.update_scores(body.get("player"), body.get("score"))
            
            # Cập nhật lịch sử từ server (để đảm bảo đồng bộ)
            history_entry = body.get("history_entry", "")
            if history_entry:
                self.add_to_history(history_entry)

            # Chuyển lượt
            self.is_my_turn = body.get("next_turn") == self.username
            self.update_turn_status()

        elif cmd == "rotate_board":
            # Đồng bộ hóa việc xoay bảng từ đối thủ
            angle = body.get("angle", 0)
            self.dart_board.rotate(angle)

        elif cmd == "game_over":
            # Hiển thị kết quả cuối cùng
            winner = body.get("winner")
            if winner:
                QMessageBox.information(self, "Trận đấu kết thúc!", f"Người chiến thắng là: {winner}")
            else:
                QMessageBox.information(self, "Trận đấu kết thúc!", "Trận đấu hòa!")
            
            # Hỏi có chơi lại không
            self.ask_play_again()

        elif cmd == "opponent_quit":
            QMessageBox.warning(self, "Thông báo", f"{self.opponent} đã thoát trận đấu.")
            self.end_game()

    def ask_play_again(self):
        reply = QMessageBox.question(
            self, "Chơi lại?", "Bạn có muốn chơi một ván mới với đối thủ này?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        
        try:
            self.tcp_client.send_object({
                "command": "play_again_response",
                "body": {"accept": reply == QMessageBox.Yes}
            })
        except Exception as e:
            print(f"Lỗi khi gửi phản hồi chơi lại: {e}")
        
        # Dù đồng ý hay không, cũng đóng cửa sổ này và chờ server xử lý
        # Nếu cả hai đồng ý, server sẽ gửi lệnh start_game mới
        # Nếu không, sẽ kết thúc
        self.end_game()

    def quit_game(self):
        reply = QMessageBox.question(
            self, "Xác nhận", "Bạn có chắc muốn thoát khỏi trận đấu?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            try:
                self.tcp_client.send_object({
                    "command": "player_quit",
                    "body": {"player": self.username}
                })
            except Exception as e:
                print(f"Lỗi khi gửi lệnh thoát: {e}")
            finally:
                self.end_game()

    def end_game(self):
        self.game_ended_signal.emit()
        self.close()