# budget_tracker/tests/test_ui.py
import unittest
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from unittest.mock import patch

# Add project root to sys.path to allow importing budget_tracker components
import os
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)

from budget_tracker.app.main import MainWindow # Assuming your main UI window is MainWindow

# It's good practice to have a QApplication instance for testing PyQt widgets.
# It only needs to be created once.
app = None

def setUpModule():
    """Create a QApplication instance before any tests run."""
    global app
    # Check if a QApplication instance already exists
    app = QApplication.instance()
    if app is None: # Create one if it doesn't
        app = QApplication(sys.argv)

def tearDownModule():
    """Clean up the QApplication instance after all tests run."""
    global app
    if app is not None:
        # app.quit() # This can sometimes hang in test environments.
        # Forcing exit might be necessary if tests don't terminate cleanly.
        pass # Often, letting it go out of scope is enough.

class TestMainWindow(unittest.TestCase):

    def setUp(self):
        """Create the main window for each test."""
        self.window = MainWindow()

    def tearDown(self):
        """Close the window after each test."""
        self.window.close()
        # QApplication.processEvents() # Ensure all events are processed before next test

    def test_window_title(self):
        """Test the main window title."""
        self.assertEqual(self.window.windowTitle(), "Budget Tracker")

    def test_main_layout_and_groups_exist(self):
        """Test if the main layout and primary group boxes are present."""
        self.assertIsNotNone(self.window.centralWidget().layout(), "Main layout should exist")

        # Check for key group boxes by their titles (assuming they are unique enough for this test)
        # A more robust way would be to set objectNames and findChild.
        group_titles = [child.title() for child in self.window.findChildren(QGroupBox)]

        self.assertIn("Add New Transaction (Spend)", group_titles)
        self.assertIn("Budget Planning", group_titles)
        self.assertIn("Current Budget Status", group_titles)
        self.assertIn("Spending Insights", group_titles)

    # --- Transaction Entry UI Tests ---
    @patch('budget_tracker.app.main.get_categories_from_api') # Mock the API call
    def test_transaction_entry_fields_exist(self, mock_get_categories):
        """Test if transaction entry fields are present."""
        mock_get_categories.return_value = [{'id': 1, 'name': 'MockCategory'}] # Simulate API response
        self.window.load_categories() # Manually call as it's in __init__

        self.assertIsNotNone(self.window.date_edit, "Date edit should exist")
        self.assertIsNotNone(self.window.description_edit, "Description edit should exist")
        self.assertIsNotNone(self.window.category_combo, "Category combo should exist")
        self.assertIsNotNone(self.window.amount_edit, "Amount edit should exist")
        self.assertIsNotNone(self.window.add_transaction_button, "Add transaction button should exist")
        self.assertTrue(self.window.category_combo.count() > 0, "Category combo should have items after load")

    @patch('budget_tracker.app.main.add_transaction_to_api')
    @patch('budget_tracker.app.main.get_categories_from_api')
    @patch('PyQt5.QtWidgets.QMessageBox.information') # Mock QMessageBox.information
    def test_add_transaction_ui_action_success(self, mock_qmessagebox_info, mock_get_categories, mock_add_transaction):
        """Test the add transaction UI action with successful API call."""
        mock_get_categories.return_value = [{'id': 1, 'name': 'Groceries', 'user_id': 1}]
        self.window.load_categories() # Populate categories

        mock_add_transaction.return_value = {'id': 123, 'message': 'Transaction added successfully'}

        # Simulate user input
        self.window.date_edit.setDate(QDate(2024, 1, 15))
        self.window.description_edit.setText("Test Purchase")
        self.window.category_combo.setCurrentIndex(0) # Select the first category
        self.window.amount_edit.setText("25.50")

        # Click the button
        self.window.add_transaction_button.click()

        mock_add_transaction.assert_called_once()
        args, kwargs = mock_add_transaction.call_args
        # self.assertEqual(kwargs['json']['user_id'], 1) # Handled in main.py by helper
        self.assertEqual(kwargs['json']['description'], "Test Purchase")
        self.assertEqual(kwargs['json']['amount'], 25.50)
        self.assertEqual(kwargs['json']['category_id'], 1) # Assuming 'Groceries' has id 1

        # Check if fields are cleared
        self.assertEqual(self.window.description_edit.text(), "")
        self.assertEqual(self.window.amount_edit.text(), "")
        mock_qmessagebox_info.assert_called_once() # Check for success message

    # --- Budget Planning UI Tests ---
    @patch('budget_tracker.app.main.get_categories_from_api')
    def test_budget_planning_fields_exist(self, mock_get_categories):
        mock_get_categories.return_value = [{'id': 1, 'name': 'MockBudgetCategory'}]
        self.window.load_categories()

        self.assertIsNotNone(self.window.budget_name_edit)
        self.assertIsNotNone(self.window.budget_start_date_edit)
        self.assertIsNotNone(self.window.budget_end_date_edit)
        self.assertIsNotNone(self.window.budget_items_table)
        self.assertIsNotNone(self.window.budget_category_combo) # For adding items
        self.assertIsNotNone(self.window.budget_item_amount_edit)
        self.assertIsNotNone(self.window.save_budget_button)

    @patch('requests.post') # Mock the direct requests.post call for saving budget
    @patch('budget_tracker.app.main.get_categories_from_api')
    @patch('PyQt5.QtWidgets.QMessageBox.information')
    def test_save_budget_plan_ui_action(self, mock_qmessagebox_info, mock_get_categories, mock_requests_post):
        mock_get_categories.return_value = [{'id': 1, 'name': 'Housing'}, {'id': 2, 'name': 'Food'}]
        self.window.load_categories()

        # Simulate response for saving budget
        mock_response_save = unittest.mock.Mock()
        mock_response_save.raise_for_status = unittest.mock.Mock() # No error
        mock_response_save.json.return_value = {'id': 1, 'name': 'My Test Budget'}

        # Simulate response for loading active budget (called after save)
        mock_response_load_active_list = unittest.mock.Mock()
        mock_response_load_active_list.raise_for_status = unittest.mock.Mock()
        mock_response_load_active_list.json.return_value = [{'id':1, 'name':'My Test Budget'}]

        mock_response_load_details = unittest.mock.Mock()
        mock_response_load_details.raise_for_status = unittest.mock.Mock()
        mock_response_load_details.json.return_value = {
            'id': 1, 'name': 'My Test Budget', 'start_date': '2024-01-01', 'end_date': '2024-01-31',
            'items_summary': [{'category_name': 'Housing', 'allocated_amount': 500, 'spent_amount': 0, 'remaining_amount': 500, 'percentage_spent': 0}]
        }
        # Configure mock_requests_post to return different values based on URL
        def side_effect_post(*args, **kwargs):
            if "budgets" in args[0] and "insights" not in args[0] and kwargs.get('json'): # Saving budget
                return mock_response_save
            return unittest.mock.DEFAULT # Should not happen in this test for post

        # Configure mock_requests_get for the load_and_display_active_budget call
        mock_requests_get = patch('requests.get').start()
        def side_effect_get(*args, **kwargs):
            if "budgets?active=true" in args[0]:
                return mock_response_load_active_list
            elif f"budgets/{mock_response_save.json()['id']}" in args[0]: # Details for the saved budget
                 return mock_response_load_details
            return unittest.mock.DEFAULT
        mock_requests_get.side_effect = side_effect_get
        self.addCleanup(mock_requests_get.stop) # Stop patch after test

        mock_requests_post.side_effect = side_effect_post


        self.window.budget_name_edit.setText("My Test Budget")
        # Add items to budget table
        self.window.budget_category_combo.setCurrentIndex(0) # Housing
        self.window.budget_item_amount_edit.setText("500")
        self.window.add_item_to_budget_table() # Simulate button click for adding item

        self.window.save_budget_button.click()

        mock_requests_post.assert_called_once() # Check that saving was attempted
        # Further assertions on the payload of mock_requests_post if needed
        mock_qmessagebox_info.assert_called_with(self.window, "Success", "Budget 'My Test Budget' saved successfully!")
        mock_requests_get.assert_any_call(f"{self.window.API_BASE_URL}/users/1/budgets?active=true")


    # --- Budget Tracking UI Tests ---
    @patch('requests.get') # Mock requests.get for loading budget status
    @patch('budget_tracker.app.main.get_categories_from_api')
    def test_load_active_budget_ui_action(self, mock_get_categories, mock_requests_get):
        mock_get_categories.return_value = [] # Not strictly needed for this test part
        self.window.load_categories()

        # Simulate API responses for loading active budget
        mock_response_active_list = unittest.mock.Mock()
        mock_response_active_list.raise_for_status = unittest.mock.Mock()
        mock_response_active_list.json.return_value = [{'id': 1, 'name': 'Active Budget Sample'}]

        mock_response_details = unittest.mock.Mock()
        mock_response_details.raise_for_status = unittest.mock.Mock()
        mock_response_details.json.return_value = {
            'id': 1, 'name': 'Active Budget Sample', 'start_date': '2024-03-01', 'end_date': '2024-03-31',
            'items_summary': [
                {'category_name': 'Groceries', 'allocated_amount': 300, 'spent_amount': 150, 'remaining_amount': 150, 'percentage_spent': 50.0},
                {'category_name': 'Utilities', 'allocated_amount': 100, 'spent_amount': 110, 'remaining_amount': -10, 'percentage_spent': 110.0}
            ]
        }

        # Configure side_effect for multiple calls to requests.get
        def side_effect_get_budget(*args, **kwargs):
            if "budgets?active=true" in args[0]:
                return mock_response_active_list
            elif "budgets/1" in args[0]: # Assuming ID 1 from active_budgets
                return mock_response_details
            return unittest.mock.DEFAULT # Should not happen
        mock_requests_get.side_effect = side_effect_get_budget

        self.window.load_active_budget_button.click()

        self.assertEqual(self.window.budget_summary_table.rowCount(), 2)
        self.assertEqual(self.window.budget_summary_table.item(0, 0).text(), "Groceries")
        self.assertEqual(self.window.budget_summary_table.item(0, 2).text(), "150.00") # Spent
        self.assertEqual(self.window.budget_summary_table.item(1, 0).text(), "Utilities")
        self.assertEqual(self.window.budget_summary_table.item(1, 2).text(), "110.00") # Spent
        # Check color for overspent
        self.assertEqual(self.window.budget_summary_table.item(1,0).background().color(), Qt.red)


    # --- Insights UI Tests ---
    @patch('requests.get') # Mock requests.get for loading insights
    @patch('budget_tracker.app.main.get_categories_from_api')
    def test_load_insights_ui_action(self, mock_get_categories, mock_requests_get):
        mock_get_categories.return_value = []
        self.window.load_categories()

        mock_response_insights = unittest.mock.Mock()
        mock_response_insights.raise_for_status = unittest.mock.Mock()
        mock_response_insights.json.return_value = [
            {'category_name': 'Food', 'total_spent': 250.75},
            {'category_name': 'Transport', 'total_spent': 120.50}
        ]
        mock_requests_get.return_value = mock_response_insights # Only one get call in this function

        self.window.insights_start_date_edit.setDate(QDate(2024, 1, 1))
        self.window.insights_end_date_edit.setDate(QDate(2024, 1, 31))
        self.window.load_insights_button.click()

        mock_requests_get.assert_called_once()
        # print(mock_requests_get.call_args) # For debugging params
        called_url = mock_requests_get.call_args[0][0]
        self.assertIn(f"{self.window.API_BASE_URL}/users/1/insights/spending_by_category", called_url)
        self.assertIn("start_date=2024-01-01", called_url)
        self.assertIn("end_date=2024-01-31", called_url)

        self.assertEqual(self.window.insights_table.rowCount(), 2)
        self.assertEqual(self.window.insights_table.item(0, 0).text(), "Food")
        self.assertEqual(self.window.insights_table.item(0, 1).text(), "250.75")
        self.assertEqual(self.window.insights_table.item(1, 0).text(), "Transport")
        self.assertEqual(self.window.insights_table.item(1, 1).text(), "120.50")

# Helper to find QGroupBox, as findChildren might be tricky with dynamic content
from PyQt5.QtWidgets import QGroupBox

# Add more tests here as UI elements are added.
# For example:
    # def test_transaction_button_exists(self):
    #     button = self.window.findChild(QPushButton, "addTransactionButton") # Assuming you set an objectName
    #     self.assertIsNotNone(button)
    #     self.assertEqual(button.text(), "Add Transaction")

    # def test_transaction_entry_fields_exist(self):
    #     date_field = self.window.findChild(QDateEdit, "dateEdit")
    #     self.assertIsNotNone(date_field)
    #     # ... and so on for other fields

    # Example of how you might test a button click if it triggers a known action
    # @patch('budget_tracker.app.main.MainWindow.some_method_called_on_click') # Mock the method
    # def test_button_click_calls_method(self, mock_method):
    #     button = self.window.findChild(QPushButton, "myButton")
    #     self.assertIsNotNone(button)
    #     # Simulate a click
    #     from PyQt5.QtTest import QTest
    #     QTest.mouseClick(button, Qt.LeftButton)
    #     mock_method.assert_called_once()


if __name__ == '__main__':
    # If you want to run this test file directly:
    # Ensure QApplication is created if not already by setUpModule
    if QApplication.instance() is None:
        current_app = QApplication(sys.argv)
        unittest.main(exit=False) # exit=False prevents sys.exit from unittest
        # current_app.exec_() # Keep event loop running if needed, or just exit
    else:
        unittest.main()
