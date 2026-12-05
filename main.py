import subprocess
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel, QLineEdit, QListWidget, QVBoxLayout, QWidget, QInputDialog ,QMessageBox,QListWidgetItem
from src.injector import inject_to_wireshark 
from src.search import fill_template, find_placeholders, load_data, search_filter
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QToolTip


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
    self.setWindowOpacity(0.95)

    # UI 
    self.search_input = QLineEdit()
    self.search_input.setPlaceholderText("Type here")  

    self.result_list = QListWidget()
     
    # connect function to UI
    self.search_input.textChanged.connect(self.update_list)


    self.search_input.returnPressed.connect(self.execute_selected)
    self.result_list.itemActivated.connect(self.execute_selected)

    # Layer
    layout = QVBoxLayout()
    layout.addWidget(self.search_input)  # Top
    layout.addWidget(self.result_list)  # Mid

    self.setLayout(layout)
    self.setStyleSheet("""
      QLineEdit {
          font-size: 18px;
          padding: 8px;
      }
      QListWidget {
          font-size: 18px;
      }
      QListWidget::item {
          padding: 8px 6px;   /* เพิ่มช่องว่าง บน-ล่าง 8px และ ซ้าย-ขวา 6px */          
      }
      QToolTip {
          font-size: 15px;
          padding: 6px;
          background-color: #2b2b2b;
          color: #ffffff;
          border: 1px solid #555555;
          border-radius:8px
      }
    """)
    # keyboard event detect
    self.search_input.installEventFilter(self)
    self.result_list.itemClicked.connect(lambda: self.search_input.setFocus())

  # find filter and show search result and show tooltip when mouse on item
  def update_list(self, query: str):
    self.current_results = search_filter(query, self.all_filters)  
    self.result_list.clear()  

    for item in self.current_results:
      display_text = f"{item['template']}"
      list_item = QListWidgetItem(display_text)
      tooltip_text = (
          f"<b>Use Case:</b> {item['use_case']}<br><br>"
          f"<b>Expected:</b> {item['expected_output']}"
      )      

      list_item.setToolTip(tooltip_text)
      self.result_list.addItem(list_item) # show search result

    # select the first line by press Enter
    if self.current_results:
      self.result_list.setCurrentRow(0)

 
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
      dialog = QInputDialog(self)
      dialog.setWindowFlags(
          Qt.WindowType.FramelessWindowHint
          | Qt.WindowType.Dialog
          | Qt.WindowType.WindowStaysOnTopHint
      )
      dialog.setWindowOpacity(0.95)
      dialog.setLabelText(f"Enter value for {p}:")
      dialog.setOkButtonText("Inject")
      dialog.setCancelButtonText("Cancel")
      dialog.resize(360, 140)

      dialog.setStyleSheet("""
          QInputDialog {
              background-color: #1e1e24;
              border: 1px solid #44475a;
              border-radius: 8px;
          }
          QLabel {
              color: #f8f8f2;
              font-size: 14px;
              font-weight: bold;
          }
          QLineEdit {
              background-color: #282a36;
              color: #ffffff;
              font-size: 15px;
              padding: 8px;
              border: 1px solid #6272a4;
              border-radius: 5px;
          }
          QDialogButtonBox {
              dialogbuttonbox-buttons-have-icons: none;  
          }
          QPushButton {
              background-color: #282a36;
              color: #f8f8f2;
              border: 1px solid #44475a;
              border-radius: 5px;
              padding: 6px 16px;
              font-size: 13px;
          }
          QPushButton:hover {
              background-color: #3884ff;
              border-color: #3884ff;
          }
      """)

      if dialog.exec():
        val = dialog.textValue()
        if not val.strip():
          return
        user_inputs[p] = val
      else:
        return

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

  def eventFilter(self, source, event):
    if source == self.search_input and event.type() == QEvent.Type.KeyPress:
      key = event.key()

      if key in (Qt.Key.Key_Down, Qt.Key.Key_Up):
        QToolTip.hideText()  
        count = self.result_list.count()
        if count > 0:
          row = self.result_list.currentRow()
          next_row = (row + 1) % count if key == Qt.Key.Key_Down else (row - 1) % count
          self.result_list.setCurrentRow(next_row)
        return True  

      # Tab to see use_case
      elif key == Qt.Key.Key_Tab:
        self.show_selected_tooltip()
        return True         

    return super().eventFilter(source, event)


  def show_selected_tooltip(self):

    if QToolTip.isVisible() == True: # press tab to hide tool tip
      QToolTip.hideText()
      return True
    else :
      item = self.result_list.currentItem()
      if item and item.toolTip():
        # show tooptip
        rect = self.result_list.visualItemRect(item)
        pos = self.result_list.viewport().mapToGlobal(rect.bottomLeft())
        QToolTip.showText(pos, item.toolTip(), self.result_list.viewport())


  

if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = WindowGUI()
  window.show()
  sys.exit(app.exec())