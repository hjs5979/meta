import sys
import mysql.connector
from PyQt5.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem, QPushButton, QLineEdit, QLabel, QMessageBox, QAbstractItemView, QHeaderView, QCheckBox
from PyQt5.QtGui import QRegularExpressionValidator
from PyQt5.QtCore import QRegularExpression
import configparser

# ConfigParser 객체 생성
config = configparser.ConfigParser()

# INI 파일 읽기
config.read('config.ini')

# 특정 섹션의 특정 값 가져오기
db_host = config['Database']['host']
db_port = config['Database']['port']
db_user = config['Database']['user']
db_pwd = config['Database']['password']

class MyApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Meta')
        self.setGeometry(200, 200, 600, 600)

        # UI 위젯 설정
        self.layout = QVBoxLayout()

        self.search_layout = QHBoxLayout()
        
        self.search_input = QLineEdit()
        self.search_layout.addWidget(self.search_input)
        self.search_input.setPlaceholderText("검색할 용어를 입력하세요...")

        self.search_button = QPushButton("검색")
        self.search_layout.addWidget(self.search_button)

        self.search_checkbox = QCheckBox("미사용 포함")
        self.search_layout.addWidget(self.search_checkbox)
        
        self.layout.addLayout(self.search_layout)
        
        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(['약어', '용어', '의미', '사용여부'])
        self.table.hideColumn(3)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)

        self.layout.addWidget(self.table)

        self.input_layout = QHBoxLayout()
        
        self.abbr_label = QLabel("약어:")
        self.abbr_input = QLineEdit()
        self.abbr_input.setMaxLength(4)
        reg_ex = QRegularExpression("[A-Za-z]+")
        str_validator = QRegularExpressionValidator(reg_ex, self)
        self.abbr_input.setValidator(str_validator)
        self.input_layout.addWidget(self.abbr_label)
        self.input_layout.addWidget(self.abbr_input)

        self.term_label = QLabel("용어:")
        self.term_input = QLineEdit()
        self.abbr_input.setMaxLength(100)
        self.input_layout.addWidget(self.term_label)
        self.input_layout.addWidget(self.term_input)

        self.mnng_label = QLabel("의미:")
        self.mnng_input = QLineEdit()
        self.abbr_input.setMaxLength(5000)
        self.input_layout.addWidget(self.mnng_label)
        self.input_layout.addWidget(self.mnng_input)

        self.use_yn_checkbox = QCheckBox("사용여부")
        self.input_layout.addWidget(self.use_yn_checkbox)
        
        self.layout.addLayout(self.input_layout)

        self.button_layout = QHBoxLayout()

        self.init_button = QPushButton("초기화")
        self.button_layout.addWidget(self.init_button)

        self.add_button = QPushButton("데이터 추가")
        self.button_layout.addWidget(self.add_button)

        self.update_button = QPushButton("데이터 수정")
        self.button_layout.addWidget(self.update_button)

        self.layout.addLayout(self.button_layout)

        self.setLayout(self.layout)
        
        # 데이터베이스 연결
        self.db_connection = None
        self.connect_db()

        # 버튼 이벤트
        self.search_button.clicked.connect(self.search_data)
        self.init_button.clicked.connect(self.init_data)
        self.add_button.clicked.connect(self.add_data)
        self.update_button.clicked.connect(self.update_data)

        # 테이블 이벤트
        self.table.itemSelectionChanged.connect(self.on_row_selected)

        # 데이터 로드
        self.search_data()

    def connect_db(self):
        try:
            self.db_connection = mysql.connector.connect(
                host=db_host,
                user=db_user,
                password=db_pwd,
                database="meta"
            )
        except mysql.connector.Error as err:
            QMessageBox.critical(self, "DB 연결 오류", f"Error: {err}")
            sys.exit(1)

    def search_data(self):
        if not self.db_connection or not self.db_connection.is_connected():
            return
        
        search_keyword = self.search_input.text()
        use_yn = "X" if self.search_checkbox.isChecked() else "Y"
        cursor = self.db_connection.cursor()
        
        # SQL LIKE 쿼리를 사용하여 검색
        query = "SELECT ABBR, TERM, MNNG, USE_YN FROM ttermdict WHERE CONCAT(ABBR,TERM,MNNG) LIKE %s"

        # 1. 용어(tterm)가 입력되었을 때 조건 추가
        if use_yn == "Y":
            query += " AND USE_YN ='Y'"

        cursor.execute(query, (f"%{search_keyword}%",))
        
        data = cursor.fetchall()
        
        self.table.setRowCount(len(data))

        for row_index, row_data in enumerate(data):
            for col_index, col_data in enumerate(row_data):
                self.table.setItem(row_index, col_index, QTableWidgetItem(str(col_data)))
        
        self.abbr_input.clear()
        self.term_input.clear()
        self.mnng_input.clear()
        self.abbr_input.setEnabled(False)

        cursor.close()
    
    def init_data(self):
        self.abbr_input.clear()
        self.term_input.clear()
        self.mnng_input.clear()
        self.abbr_input.setEnabled(True)

    def add_data(self):
        if not self.db_connection or not self.db_connection.is_connected():
            QMessageBox.warning(self, "오류", "데이터베이스에 연결되지 않았습니다.")
            return

        abbr = self.abbr_input.text().upper()
        term = self.term_input.text()
        mnng = self.mnng_input.text()

        if not abbr or not term:
            QMessageBox.warning(self, "입력 오류", "약어와 용어를 모두 입력하세요.")
            return

        cursor = self.db_connection.cursor()
        query = "INSERT INTO ttermdict (ABBR, TERM, MNNG) VALUES (%s, %s, %s)"
        values = (abbr, term, mnng)
        
        try:
            cursor.execute(query, values)
            self.db_connection.commit()
            QMessageBox.information(self, "성공", "데이터가 성공적으로 추가되었습니다.")
            self.abbr_input.clear()
            self.term_input.clear()
            self.mnng_input.clear()
            self.search_input.clear()
            self.search_checkbox.setChecked(False)
            self.search_data() # 데이터 추가 후 목록 새로고침
        except mysql.connector.Error as err:
            QMessageBox.critical(self, "데이터 추가 오류", f"Error: {err}")
        finally:
            cursor.close()
    
    def update_data(self):
        if not self.db_connection or not self.db_connection.is_connected():
            QMessageBox.warning(self, "오류", "데이터베이스에 연결되지 않았습니다.")
            return

        abbr = self.abbr_input.text()
        term = self.term_input.text()
        mnng = self.mnng_input.text()

        if not abbr or not term:
            QMessageBox.warning(self, "입력 오류", "약어와 용어를 모두 입력하세요.")
            return

        cursor = self.db_connection.cursor()
        abbr = self.abbr_input.text()

        query = "SELECT ABBR, TERM, MNNG FROM ttermdict WHERE ABBR = %s"
        cursor.execute(query, (f"{abbr}",))
        
        data = cursor.fetchall()
        
        if(len(data) != 1):
            QMessageBox.warning(self, "수정 오류", "해당하는 약어가 없습니다.")
            return
        
        use_yn = "Y" if self.use_yn_checkbox.isChecked() else "N"

        query = "UPDATE ttermdict SET TERM = %s, MNNG = %s, USE_YN = %s WHERE ABBR = %s"
        values = (term, mnng, use_yn, abbr)
        
        try:
            cursor.execute(query, values)
            self.db_connection.commit()
            QMessageBox.information(self, "성공", "데이터가 성공적으로 수정되었습니다.")
            self.abbr_input.clear()
            self.term_input.clear()
            self.mnng_input.clear()
            self.search_input.clear()
            self.search_checkbox.setChecked(False)
            self.search_data() # 데이터 추가 후 목록 새로고침
        except mysql.connector.Error as err:
            QMessageBox.critical(self, "데이터 수정 오류", f"Error: {err}")
        finally:
            cursor.close()
    
    def on_row_selected(self):
        selected_items = self.table.selectedItems()
        
        # 선택된 행이 없을 경우 함수 종료
        if not selected_items:
            return
        
        # 첫 번째 선택된 행의 인덱스를 가져옴
        row_index = selected_items[0].row()

        # 해당 행의 모든 셀 데이터를 가져옴
        abbr = self.table.item(row_index, 0).text()
        term = self.table.item(row_index, 1).text()
        mnng = self.table.item(row_index, 2).text()
        use_yn = self.table.item(row_index, 3).text()

        # 가져온 데이터를 입력창에 표시하는 예시
        self.abbr_input.setText(abbr)
        self.term_input.setText(term)
        self.mnng_input.setText(mnng)
        self.use_yn_checkbox.setChecked(use_yn == "Y")

if __name__ == '__main__':
    app = QApplication(sys.argv)
    my_app = MyApp()
    my_app.show()
    sys.exit(app.exec_())