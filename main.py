import subprocess
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel, QLineEdit, QListWidget, QVBoxLayout, QWidget, QInputDialog ,QMessageBox
from src.injector import inject_to_wireshark # เช็กชื่อฟังก์ชันใน injector.py ให้ตรงกัน
from src.search import fill_template, find_placeholders, load_data, search_filter

class WindowGUI(QWidget):

  def __init__(self):
    super().__init__()
    self.all_filters = load_data()
    
    self.init_ui()
    self.update_list("")

  def init_ui(self):
    # Window
    self.setWindowFlags(
        Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
    )
    self.resize(800, 450)

    # UI 
    self.search_input = QLineEdit()
    self.search_input.setPlaceholderText("Type here")  

    self.result_list = QListWidget()

    self.info_label = QLabel("Select a filter to see details")  
    self.info_label.setWordWrap(True)  
    # connect function to UI
    self.search_input.textChanged.connect(self.update_list)

    self.result_list.currentRowChanged.connect(self.update_info)

    self.search_input.returnPressed.connect(self.execute_selected)
    self.result_list.itemActivated.connect(self.execute_selected)

    # Layer
    layout = QVBoxLayout()
    layout.addWidget(self.search_input)  # Top
    layout.addWidget(self.result_list)  # Mid
    layout.addWidget(self.info_label)  # Tail
    self.setLayout(layout)

  # find filter and show search result
  def update_list(self, query: str):
    self.current_results = search_filter(query, self.all_filters)  # <-- ส่ง query กับ self.all_filters
    self.result_list.clear()  # ล้างรายการเก่าบนหน้าจอออกก่อน

    for item in self.current_results:
      self.result_list.addItem(
          item["template"]
      )  # show search result

    # select the first line by press Enter
    if self.current_results:
      self.result_list.setCurrentRow(0)

  # show the use_case ,expect_output of the filter that user has select
  def update_info(self, row: int):
    if 0 <= row < len(self.current_results):
      selected = self.current_results[row]
      self.info_label.setText(
          f"Use Case: {selected['use_case']}\nExpected: {selected['expected_output']}"
      )

  # insert the value to complete filter
  def execute_selected(self):
    row = self.result_list.currentRow()
    if row < 0 or row >= len(self.current_results):
      return

    selected = self.current_results[row]
    template = selected["template"]

    
    params = find_placeholders(template)
    user_inputs = {}

    for p in params:
      val, ok = QInputDialog.getText(
          self, "Fill Parameter", f"Enter value for {p}:"
      )
      if not ok:
        return  
      user_inputs[p] = val

    # combline value to the select filter
    final_filter = fill_template(template,user_inputs )

    self.hide() 

    try:
      inject_to_wireshark(final_filter)
      exit()  
    except subprocess.CalledProcessError:
      self.show() 
      QMessageBox.warning(
          self, "Error", "หาหน้าต่าง Wireshark ไม่เจอ (เปิดโปรแกรมไว้หรือยัง?)"
      )

  #esc escape
  def keyPressEvent(self, event):
    if event.key() == Qt.Key.Key_Escape:  
      self.close()
    elif event.key() == Qt.Key.Key_Down:
          self.result_list.setFocus()

if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = WindowGUI()
  window.show()
  sys.exit(app.exec())