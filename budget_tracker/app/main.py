# budget_tracker/app/main.py
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel,
                             QLineEdit, QPushButton, QVBoxLayout, QHBoxLayout,
                             QFormLayout, QComboBox, QDateEdit, QMessageBox,
                             QTableWidget, QTableWidgetItem, QHeaderView, QDialog,
                             QDialogButtonBox, QGroupBox)
from PyQt5.QtCore import Qt, QDate
from PyQt5.QtGui import QFont
import requests # For API calls - will need to be added to requirements.txt

# Configuration for the backend API URL
# In a real app, this might come from a config file or environment variable
API_BASE_URL = "http://127.0.0.1:5000"

# --- Helper Functions for API calls ---
def get_categories_from_api():
    """Fetches categories from the backend."""
    try:
        response = requests.get(f"{API_BASE_URL}/categories")
        response.raise_for_status() # Raise an exception for HTTP errors
        return response.json()
    except requests.exceptions.RequestException as e:
        QMessageBox.warning(None, "API Error", f"Could not fetch categories: {e}")
        return []

def add_transaction_to_api(data):
    """Adds a transaction via the backend API."""
    try:
        # Assuming user_id is 1 for now. This needs proper user management later.
        data_with_user = {**data, "user_id": 1}
        response = requests.post(f"{API_BASE_URL}/transactions", json=data_with_user)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        QMessageBox.warning(None, "API Error", f"Could not add transaction: {e}")
        return None

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Budget Tracker")
        self.setGeometry(100, 100, 900, 700)

        self.init_ui()
        self.load_categories() # Load categories when the window is initialized

    def init_ui(self):
        """Initializes the main UI layout and widgets."""
        main_widget = QWidget()
        self.setCentralWidget(main_widget)

        layout = QVBoxLayout(main_widget)

        # Title Label
        title_label = QLabel("Budget Tracker Dashboard")
        title_label.setFont(QFont("Arial", 20, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # --- Transaction Entry Section ---
        transaction_group = QGroupBox("Add New Transaction (Spend)")
        transaction_layout = QFormLayout()

        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        transaction_layout.addRow("Date:", self.date_edit)

        self.description_edit = QLineEdit()
        transaction_layout.addRow("Description:", self.description_edit)

        self.category_combo = QComboBox()
        # Categories will be loaded by load_categories()
        transaction_layout.addRow("Category:", self.category_combo)

        self.amount_edit = QLineEdit()
        # Add validator for amount if needed (e.g., QDoubleValidator)
        transaction_layout.addRow("Amount:", self.amount_edit)

        self.add_transaction_button = QPushButton("Add Transaction")
        self.add_transaction_button.clicked.connect(self.add_transaction)
        transaction_layout.addRow(self.add_transaction_button)

        transaction_group.setLayout(transaction_layout)
        layout.addWidget(transaction_group)

        # --- Budget Planning Section ---
        self.budget_planning_group = QGroupBox("Budget Planning")
        self.init_budget_planning_ui(self.budget_planning_group)
        layout.addWidget(self.budget_planning_group)

        # --- Budget Tracking / Visualization Section ---
        self.budget_tracking_group = QGroupBox("Current Budget Status")
        self.init_budget_tracking_ui(self.budget_tracking_group)
        layout.addWidget(self.budget_tracking_group)

        # --- Insights Section ---
        self.insights_group = QGroupBox("Spending Insights")
        self.init_insights_ui(self.insights_group) # Call the new method
        layout.addWidget(self.insights_group)

        # --- Spacer ---
        layout.addStretch()

    def init_budget_planning_ui(self, group_box):
        """Initializes the UI for budget planning."""
        layout = QVBoxLayout()

        form_layout = QFormLayout()
        self.budget_name_edit = QLineEdit("Monthly Budget") # Default name
        form_layout.addRow("Budget Name:", self.budget_name_edit)

        self.budget_start_date_edit = QDateEdit(QDate.currentDate().addMonths(-1).startOfMonth()) # Start of last month
        self.budget_start_date_edit.setCalendarPopup(True)
        form_layout.addRow("Start Date:", self.budget_start_date_edit)

        self.budget_end_date_edit = QDateEdit(QDate.currentDate().startOfMonth().addDays(-1)) # End of last month
        self.budget_end_date_edit.setCalendarPopup(True)
        form_layout.addRow("End Date:", self.budget_end_date_edit)

        layout.addLayout(form_layout)

        # Table for budget items
        self.budget_items_table = QTableWidget()
        self.budget_items_table.setColumnCount(3)
        self.budget_items_table.setHorizontalHeaderLabels(["Category", "Allocated Amount", "Remove"])
        self.budget_items_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.budget_items_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Interactive)
        self.budget_items_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Fixed)
        self.budget_items_table.setColumnWidth(2, 80)
        layout.addWidget(self.budget_items_table)

        # Add item to budget table
        add_item_layout = QHBoxLayout()
        self.budget_category_combo = QComboBox() # For selecting category to add
        self.budget_item_amount_edit = QLineEdit()
        self.budget_item_amount_edit.setPlaceholderText("Amount")
        add_item_button = QPushButton("Add Category to Budget")
        add_item_button.clicked.connect(self.add_item_to_budget_table)

        add_item_layout.addWidget(QLabel("Category:"))
        add_item_layout.addWidget(self.budget_category_combo, 1)
        add_item_layout.addWidget(QLabel("Amount:"))
        add_item_layout.addWidget(self.budget_item_amount_edit, 1)
        add_item_layout.addWidget(add_item_button)
        layout.addLayout(add_item_layout)

        self.save_budget_button = QPushButton("Save Budget Plan")
        self.save_budget_button.clicked.connect(self.save_budget_plan)
        layout.addWidget(self.save_budget_button)

        group_box.setLayout(layout)

    def init_budget_tracking_ui(self, group_box):
        """Initializes the UI for displaying budget tracking information."""
        layout = QVBoxLayout()

        self.budget_status_label = QLabel("Select or create a budget to see its status.")
        self.budget_status_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.budget_status_label)

        self.budget_summary_table = QTableWidget()
        self.budget_summary_table.setColumnCount(5)
        self.budget_summary_table.setHorizontalHeaderLabels([
            "Category", "Allocated", "Spent", "Remaining", "% Spent"
        ])
        for i in range(5):
            self.budget_summary_table.horizontalHeader().setSectionResizeMode(i, QHeaderView.Stretch)
        self.budget_summary_table.setEditTriggers(QTableWidget.NoEditTriggers) # Read-only
        layout.addWidget(self.budget_summary_table)

        self.load_active_budget_button = QPushButton("Load Active Budget Details")
        self.load_active_budget_button.clicked.connect(self.load_and_display_active_budget)
        layout.addWidget(self.load_active_budget_button)

        group_box.setLayout(layout)

    def init_insights_ui(self, group_box):
        """Initializes the UI for displaying insights."""
        layout = QVBoxLayout()

        self.insights_label = QLabel("Spending Insights")
        self.insights_label.setFont(QFont("Arial", 14, QFont.Bold))
        self.insights_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.insights_label)

        # Date range for insights
        insights_date_layout = QFormLayout()
        self.insights_start_date_edit = QDateEdit(QDate.currentDate().addDays(-30)) # Default to last 30 days
        self.insights_start_date_edit.setCalendarPopup(True)
        insights_date_layout.addRow("Start Date:", self.insights_start_date_edit)

        self.insights_end_date_edit = QDateEdit(QDate.currentDate())
        self.insights_end_date_edit.setCalendarPopup(True)
        insights_date_layout.addRow("End Date:", self.insights_end_date_edit)
        layout.addLayout(insights_date_layout)

        self.load_insights_button = QPushButton("Load Spending Insights")
        self.load_insights_button.clicked.connect(self.load_and_display_insights)
        layout.addWidget(self.load_insights_button)

        self.insights_table = QTableWidget()
        self.insights_table.setColumnCount(2)
        self.insights_table.setHorizontalHeaderLabels(["Category", "Total Spent"])
        self.insights_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.insights_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.insights_table.setEditTriggers(QTableWidget.NoEditTriggers)
        layout.addWidget(self.insights_table)

        group_box.setLayout(layout)

    def load_and_display_insights(self):
        """Fetches and displays spending by category insights."""
        user_id = 1 # Hardcoded for now
        start_date = self.insights_start_date_edit.date().toString("yyyy-MM-dd")
        end_date = self.insights_end_date_edit.date().toString("yyyy-MM-dd")

        try:
            response = requests.get(
                f"{API_BASE_URL}/users/{user_id}/insights/spending_by_category",
                params={"start_date": start_date, "end_date": end_date}
            )
            response.raise_for_status()
            insights_data = response.json()

            self.insights_table.setRowCount(0) # Clear previous data
            if not insights_data:
                QMessageBox.information(self, "Insights", "No spending data found for the selected period.")
                return

            for row, item in enumerate(insights_data):
                self.insights_table.insertRow(row)
                self.insights_table.setItem(row, 0, QTableWidgetItem(item['category_name']))

                amount_item = QTableWidgetItem(f"{item['total_spent']:.2f}")
                amount_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.insights_table.setItem(row, 1, amount_item)

        except requests.exceptions.RequestException as e:
            error_message = f"Could not load insights: {e}"
            if e.response is not None:
                try:
                    error_detail = e.response.json().get('error', e.response.text)
                    error_message += f"\nServer says: {error_detail}"
                except ValueError:
                    pass
            QMessageBox.warning(self, "API Error", error_message)


    def load_categories(self):
        """Loads categories from the API and populates relevant combo boxes."""
        self.categories_data = get_categories_from_api()
        self.category_combo.clear() # For transactions
        self.budget_category_combo.clear() # For budget planning

        if self.categories_data:
            for category in self.categories_data:
                self.category_combo.addItem(category['name'], userData=category['id'])
                self.budget_category_combo.addItem(category['name'], userData=category['id'])
        else:
            no_cat_msg = "No categories found"
            self.category_combo.addItem(no_cat_msg, userData=None)
            self.budget_category_combo.addItem(no_cat_msg, userData=None)

    def add_item_to_budget_table(self):
        """Adds a selected category and amount to the budget items table."""
        category_id = self.budget_category_combo.currentData()
        category_name = self.budget_category_combo.currentText()
        amount_str = self.budget_item_amount_edit.text().strip()

        if category_id is None or category_name == "No categories found":
            QMessageBox.warning(self, "Input Error", "Please select a valid category.")
            return
        if not amount_str:
            QMessageBox.warning(self, "Input Error", "Please enter an allocated amount.")
            return
        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("Amount must be positive.")
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Invalid amount. Please enter a positive number.")
            return

        # Check if category already in table
        for row in range(self.budget_items_table.rowCount()):
            if self.budget_items_table.item(row, 0).data(Qt.UserRole) == category_id:
                QMessageBox.information(self, "Info", f"Category '{category_name}' is already in the budget plan.")
                return

        row_position = self.budget_items_table.rowCount()
        self.budget_items_table.insertRow(row_position)

        cat_item = QTableWidgetItem(category_name)
        cat_item.setData(Qt.UserRole, category_id) # Store ID
        cat_item.setFlags(cat_item.flags() & ~Qt.ItemIsEditable) # Make category name not editable in table
        self.budget_items_table.setItem(row_position, 0, cat_item)

        amount_item = QTableWidgetItem(f"{amount:.2f}")
        amount_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.budget_items_table.setItem(row_position, 1, amount_item)

        remove_button = QPushButton("Remove")
        remove_button.clicked.connect(lambda _, r=row_position: self.remove_budget_item_row(r))
        self.budget_items_table.setCellWidget(row_position, 2, remove_button)

        self.budget_item_amount_edit.clear()

    def remove_budget_item_row(self, row):
        """Removes a row from the budget items table."""
        self.budget_items_table.removeRow(row)
        # Adjust indices for remove buttons in subsequent rows if necessary (complex if many removals)
        # For simplicity, this example doesn't re-index button connections dynamically after removal.
        # A more robust way is to find the button's row when clicked, not rely on initial 'r'.

    def save_budget_plan(self):
        """Collects data from the budget planning UI and sends it to the backend."""
        budget_name = self.budget_name_edit.text().strip()
        start_date = self.budget_start_date_edit.date().toString("yyyy-MM-dd")
        end_date = self.budget_end_date_edit.date().toString("yyyy-MM-dd")

        if not budget_name:
            QMessageBox.warning(self, "Input Error", "Budget name cannot be empty.")
            return

        items = []
        for row in range(self.budget_items_table.rowCount()):
            category_id = self.budget_items_table.item(row, 0).data(Qt.UserRole)
            try:
                allocated_amount = float(self.budget_items_table.item(row, 1).text())
            except (ValueError, TypeError):
                QMessageBox.warning(self, "Input Error", f"Invalid amount for category '{self.budget_items_table.item(row, 0).text()}' in budget plan.")
                return
            items.append({"category_id": category_id, "allocated_amount": allocated_amount})

        if not items:
            QMessageBox.warning(self, "Input Error", "Budget plan must contain at least one category item.")
            return

        budget_data = {
            "name": budget_name,
            "start_date": start_date,
            "end_date": end_date,
            "items": items,
            # user_id will be handled by the API helper or backend (hardcoded to 1 for now)
        }

        # API call to save budget (user_id=1 is placeholder)
        # response = requests.post(f"{API_BASE_URL}/users/1/budgets", json=budget_data)
        try:
            # Hardcoding user_id=1 for now
            response = requests.post(f"{API_BASE_URL}/users/1/budgets", json=budget_data)
            response.raise_for_status()
            QMessageBox.information(self, "Success", f"Budget '{budget_name}' saved successfully!")
            # Optionally, clear the form or load the new budget status
            self.load_and_display_active_budget() # Refresh budget status
        except requests.exceptions.RequestException as e:
            error_message = f"Could not save budget: {e}"
            if e.response is not None:
                try:
                    error_detail = e.response.json().get('error', e.response.text)
                    error_message += f"\nServer says: {error_detail}"
                except ValueError: # If response is not JSON
                    pass
            QMessageBox.critical(self, "API Error", error_message)


    def load_and_display_active_budget(self):
        """Fetches the current/active budget details and displays them."""
        # Assuming user_id=1 for now
        user_id = 1
        try:
            # Get active budget(s) for the user
            # The API for /users/<user_id>/budgets?active=true should return the current one
            response = requests.get(f"{API_BASE_URL}/users/{user_id}/budgets?active=true")
            response.raise_for_status()
            active_budgets = response.json()

            if not active_budgets:
                self.budget_status_label.setText("No active budget found for the current period.")
                self.budget_summary_table.setRowCount(0) # Clear table
                return

            # Assuming the first active budget is the one we want to display details for
            active_budget_id = active_budgets[0]['id']
            budget_name = active_budgets[0]['name']

            # Fetch detailed summary for this budget
            details_response = requests.get(f"{API_BASE_URL}/budgets/{active_budget_id}")
            details_response.raise_for_status()
            budget_details = details_response.json()

            self.budget_status_label.setText(f"Status for Budget: '{budget_name}' ({budget_details['start_date']} to {budget_details['end_date']})")
            self.display_budget_summary(budget_details.get('items_summary', []))

        except requests.exceptions.RequestException as e:
            self.budget_status_label.setText("Error loading budget status.")
            self.budget_summary_table.setRowCount(0)
            QMessageBox.warning(self, "API Error", f"Could not load budget details: {e}")
        except IndexError:
             self.budget_status_label.setText("No active budget returned by API.")
             self.budget_summary_table.setRowCount(0)


    def display_budget_summary(self, summary_items):
        """Populates the budget summary table with data."""
        self.budget_summary_table.setRowCount(0) # Clear previous data
        if not summary_items:
            # Handled by budget_status_label mostly
            return

        for row, item in enumerate(summary_items):
            self.budget_summary_table.insertRow(row)
            self.budget_summary_table.setItem(row, 0, QTableWidgetItem(item['category_name']))

            allocated_item = QTableWidgetItem(f"{item['allocated_amount']:.2f}")
            allocated_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.budget_summary_table.setItem(row, 1, allocated_item)

            spent_item = QTableWidgetItem(f"{item['spent_amount']:.2f}")
            spent_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.budget_summary_table.setItem(row, 2, spent_item)

            remaining_item = QTableWidgetItem(f"{item['remaining_amount']:.2f}")
            remaining_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.budget_summary_table.setItem(row, 3, remaining_item)

            percentage_spent_item = QTableWidgetItem(f"{item['percentage_spent']:.1f}%")
            percentage_spent_item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.budget_summary_table.setItem(row, 4, percentage_spent_item)

            # Color coding for budget lapses
            if item['remaining_amount'] < 0: # Overspent
                for col in range(5):
                    self.budget_summary_table.item(row, col).setBackground(Qt.red)
                    self.budget_summary_table.item(row, col).setForeground(Qt.white)
            elif item['percentage_spent'] > 80: # Nearing limit
                 for col in range(5): # Color the whole row
                    self.budget_summary_table.item(row,col).setBackground(Qt.yellow)




    def add_transaction(self):
        """Handles adding a new transaction."""
        date = self.date_edit.date().toString("yyyy-MM-dd")
        description = self.description_edit.text().strip()
        category_id = self.category_combo.currentData() # Get ID from userData
        category_name = self.category_combo.currentText()
        amount_str = self.amount_edit.text().strip()

        if not description:
            QMessageBox.warning(self, "Input Error", "Description cannot be empty.")
            return
        if category_id is None:
            QMessageBox.warning(self, "Input Error", "Please select a valid category. Ensure backend is running and categories exist.")
            return
        if not amount_str:
            QMessageBox.warning(self, "Input Error", "Amount cannot be empty.")
            return

        try:
            amount = float(amount_str)
            if amount <= 0:
                raise ValueError("Amount must be positive.")
        except ValueError:
            QMessageBox.warning(self, "Input Error", "Invalid amount. Please enter a positive number.")
            return

        transaction_data = {
            "date": date, # API expects YYYY-MM-DD or ISO
            "description": description,
            "category_id": category_id,
            "amount": amount
        }

        # For now, we assume user_id=1 will be handled by add_transaction_to_api
        # In a real app, user_id would come from login state.

        response = add_transaction_to_api(transaction_data)
        if response and response.get('id'):
            QMessageBox.information(self, "Success", f"Transaction '{description}' added successfully!")
            self.description_edit.clear()
            self.amount_edit.clear()
            # Optionally, refresh a transaction list display here
        else:
            QMessageBox.critical(self, "API Error", "Failed to add transaction. Check backend logs.")


def start_ui():
    # Ensure QApplication instance exists
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    # This is for running the UI independently for development if needed.
    start_ui()
