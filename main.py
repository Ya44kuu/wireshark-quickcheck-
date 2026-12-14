import subprocess
import sys
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel, QLineEdit, QListWidget, QVBoxLayout, QWidget,QListWidgetItem
from src.injector import inject_to_wireshark 
from src.search import fill_template, find_placeholders, load_data, search_filter
from PyQt6.QtCore import QEvent, Qt
from PyQt6.QtWidgets import QToolTip


class WindowGUI(QWidget):

  def __init__(self):
    super().__init__()
    self.all_filters = load_data()
    
    self.init_ui()
  
    #set mode to switch between "search" and "input"
    self.mode = "SEARCH"
    self.pending_template = ""
    self.pending_params = []
    self.param_index = 0
    self.user_inputs = {}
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

  # find filter and show search result and show tooltip when mouse on item (check by mode)
  def update_list(self, query: str):
    if self.mode == "INPUT":
      self.render_param_preview(query)
      return
    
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

  def render_param_preview(self, current_val:str):

    current_key = self.pending_params[self.param_index]
    preview = self.pending_template

    # insert inputs and show what you type realtime
    for k,v in self.user_inputs.items():
      preview = preview.replace(f"{{{k}}}",v)

    display_val = current_val if current_val else f"[{current_key}]"
    preview = preview.replace(f"{{{current_key}}}",display_val)

    self.result_list.clear()
    self.result_list.addItem(f"Step {self.param_index + 1}/{len(self.pending_params)} — Filling: {{{current_key}}}")
    self.result_list.addItem(f"Preview:  {preview}")


  # insert the value to complete filter
  def execute_selected(self):
    if self.mode == "SEARCH":
      item = self.result_list.currentItem()
      if not item:
        return

      template = item.text()
      params = find_placeholders(template)

      if not params:
        inject_to_wireshark(template)
        self.close()
        return

      #if template have param turn in to "input" mode

      self.mode = "INPUT"
      self.pending_template = template
      self.pending_params = params
      self.param_index = 0
      self.user_inputs = {}

      self.search_input.setPlaceholderText(f"Enter {params[0]} (Esc to cancel)...")
      self.search_input.clear()

    elif self.mode == "INPUT":
      val = self.search_input.text().strip()
      if not val:
        return

      current_key = self.pending_params[self.param_index]
      self.user_inputs[current_key] = val
      self.param_index += 1

      if self.param_index < len(self.pending_params):
        next_key = self.pending_params[self.param_index]
        self.search_input.setPlaceholderText( f"Enter {next_key} Esc to cancel...")
        self.search_input.clear()
      else:
        final_filter = fill_template(self.pending_template,self.user_inputs)

        self.mode = "SEARCH"
        self.search_input.setPlaceholderText("Type here...")
        self.search_input.clear() 

        inject_to_wireshark(final_filter)
        self.close()
  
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

  # tap esc to return in input mode
  def keyPressEvent(self, event):
    if event.key() == Qt.Key.Key_Escape:
      if self.mode == "INPUT":
        self.mode = "SEARCH"
        self.search_input.setPlaceholderText("Type here")
        self.search_input.clear()
      else:
        self.close()

if __name__ == "__main__":
  app = QApplication(sys.argv)
  window = WindowGUI()
  window.show()
  sys.exit(app.exec())