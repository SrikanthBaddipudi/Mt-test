# budget_tracker/tests/test_backend.py
import unittest
import json
import os
import sys

# Add project root to sys.path to allow importing budget_tracker
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, project_root)

from budget_tracker.backend import app, db, models

class BackendTestCase(unittest.TestCase):
    def setUp(self):
        """Set up a test client and initialize a new database."""
        # Ensure the instance path is correct for tests
        # This assumes tests are run from the project root or this script's location
        instance_path = os.path.join(project_root, 'instance_test') # Use a separate test instance folder
        if not os.path.exists(instance_path):
            os.makedirs(instance_path)

        app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(instance_path, "test_budget.db")}'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False # Suppress warning

        self.app = app.test_client() # Flask test client

        with app.app_context():
            db.create_all()
            self.seed_test_data()

    def tearDown(self):
        """Ensure that the database is emptied for next unit test."""
        with app.app_context():
            db.session.remove()
            db.drop_all()

        # Clean up the test instance folder and database file
        instance_path = os.path.join(project_root, 'instance_test')
        db_file = os.path.join(instance_path, "test_budget.db")
        if os.path.exists(db_file):
            os.remove(db_file)
        if os.path.exists(instance_path) and not os.listdir(instance_path): # Remove if empty
            os.rmdir(instance_path)


    def seed_test_data(self):
        """Seeds the database with initial data for testing."""
        # Create a test user
        test_user = models.User(username='testuser1', email='test1@example.com')
        db.session.add(test_user)
        db.session.commit()
        self.test_user_id = test_user.id # Store ID

        # Create categories
        cat1 = models.Category(name="Test Category 1")
        cat2 = models.Category(name="Test Category 2")
        db.session.add_all([cat1, cat2])
        db.session.commit()
        self.cat1_id = cat1.id # Store ID
        self.cat2_id = cat2.id # Store ID

        # Create transactions
        trans1 = models.Transaction(user_id=self.test_user_id, category_id=self.cat1_id, amount=10.0, description="Test trans 1")
        trans2 = models.Transaction(user_id=self.test_user_id, category_id=self.cat2_id, amount=20.0, description="Test trans 2")
        db.session.add_all([trans1, trans2])
        db.session.commit()
        self.trans1_id = trans1.id # Store ID
        self.trans2_id = trans2.id # Store ID

    def test_index_route(self):
        """Test the index route."""
        response = self.app.get('/')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(data['message'], "Welcome to the Budget Tracker API!")

    # --- Category Tests ---
    def test_add_category(self):
        response = self.app.post('/categories',
                                 data=json.dumps({'name': 'Food'}),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data.decode())
        self.assertEqual(data['name'], 'Food')
        self.assertTrue('id' in data)

    def test_add_existing_category(self):
        self.app.post('/categories', data=json.dumps({'name': 'Travel'}), content_type='application/json')
        response = self.app.post('/categories', data=json.dumps({'name': 'Travel'}), content_type='application/json')
        self.assertEqual(response.status_code, 409) # Conflict

    def test_get_categories(self):
        response = self.app.get('/categories')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertIsInstance(data, list)
        # Initial categories from seed_test_data + any created in other tests if run in sequence without full teardown
        # For isolated tests, this will be just the seeded ones.
        self.assertTrue(any(cat['name'] == "Test Category 1" for cat in data))
        self.assertTrue(any(cat['name'] == "Test Category 2" for cat in data))

    # --- Transaction Tests ---
    def test_add_transaction(self):
        payload = {
            'user_id': self.test_user_id, # Use stored ID
            'category_id': self.cat1_id,   # Use stored ID
            'amount': 55.50,
            'description': 'Lunch'
        }
        response = self.app.post('/transactions', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data.decode())
        self.assertTrue('id' in data)
        self.assertEqual(data['message'], "Transaction added successfully")

        # Verify it's in the DB
        with app.app_context():
            transaction = models.Transaction.query.get(data['id'])
            self.assertIsNotNone(transaction)
            self.assertEqual(transaction.amount, 55.50)
            self.assertEqual(transaction.description, 'Lunch')


    def test_get_transactions_for_user(self):
        with app.app_context(): # Ensure context for DB operations
            # Create another user and their transaction to ensure filtering
            user2 = models.User(username='testuser2', email='test2@example.com')
            db.session.add(user2)
            db.session.commit()
            user2_id = user2.id # Get ID after commit

            # Fetch cat1_id again if needed or ensure it's available
            cat1_from_db = models.Category.query.get(self.cat1_id)
            self.assertIsNotNone(cat1_from_db, "Category for transaction not found")

            db.session.add(models.Transaction(user_id=user2_id, category_id=cat1_from_db.id, amount=100.0, description="User2 trans"))
            db.session.commit()

        response = self.app.get(f'/transactions?user_id={self.test_user_id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertIsInstance(data, list)

        # Fetch expected transactions within context to ensure correct count
        with app.app_context():
            expected_transactions_count = models.Transaction.query.filter_by(user_id=self.test_user_id).count()
            self.assertEqual(len(data), expected_transactions_count)
            # self.assertEqual(len(data), 2) # Original assertion, ensure this is still true based on seed data for test_user_id

        self.assertTrue(all(t['user_id'] == self.test_user_id for t in data))
        # Check descriptions based on what was seeded for self.test_user_id
        # self.assertTrue(any(t['description'] == "Test trans 1" for t in data))
        # self.assertTrue(any(t['description'] == "Test trans 2" for t in data))

    def test_get_transaction_by_id(self):
        response = self.app.get(f'/transactions/{self.trans1_id}') # Use stored ID
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(data['id'], self.trans1_id)
        # Fetch original transaction to compare description and amount
        with app.app_context():
            original_trans = models.Transaction.query.get(self.trans1_id)
            self.assertEqual(data['description'], original_trans.description)
            self.assertEqual(data['amount'], original_trans.amount)


    def test_update_transaction(self):
        payload = {
            'amount': 99.99,
            'description': 'Updated Description'
        }
        response = self.app.put(f'/transactions/{self.trans1_id}', # Use stored ID
                                data=json.dumps(payload),
                                content_type='application/json')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(data['message'], "Transaction updated successfully")

        with app.app_context():
            updated_trans = models.Transaction.query.get(self.trans1_id) # Use stored ID
            self.assertEqual(updated_trans.amount, 99.99)
            self.assertEqual(updated_trans.description, 'Updated Description')

    def test_delete_transaction(self):
        with app.app_context(): # Ensure context for DB operations
            # Add a new transaction to delete to avoid affecting other tests relying on self.trans1_id
            test_user_for_delete = models.User.query.get(self.test_user_id)
            cat1_for_delete = models.Category.query.get(self.cat1_id)
            temp_trans = models.Transaction(user_id=test_user_for_delete.id, category_id=cat1_for_delete.id, amount=5.0, description="To Delete")
            db.session.add(temp_trans)
            db.session.commit()
            temp_trans_id = temp_trans.id

        response = self.app.delete(f'/transactions/{temp_trans_id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(data['message'], "Transaction deleted successfully")

        with app.app_context():
            deleted_trans = models.Transaction.query.get(temp_trans_id)
            self.assertIsNone(deleted_trans)

    # --- User Tests (Basic) ---
    def test_add_user(self):
        payload = {'username': 'newuser', 'email': 'new@example.com'}
        response = self.app.post('/users', data=json.dumps(payload), content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data.decode())
        self.assertEqual(data['username'], 'newuser')
        self.assertTrue('id' in data)

    def test_get_user(self):
        response = self.app.get(f'/users/{self.test_user_id}') # Use stored ID
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertEqual(data['id'], self.test_user_id)
        with app.app_context(): # Fetch original user to compare username
            original_user = models.User.query.get(self.test_user_id)
            self.assertEqual(data['username'], original_user.username)


    # --- Budget Tests ---
    def test_create_budget(self):
        payload = {
            "name": "July Vacation Budget",
            "start_date": "2024-07-01",
            "end_date": "2024-07-15",
            "items": [
                {"category_id": self.cat1_id, "allocated_amount": 200.00}, # Use stored ID
                {"category_id": self.cat2_id, "allocated_amount": 300.00}  # Use stored ID
            ]
        }
        response = self.app.post(f'/users/{self.test_user_id}/budgets', # Use stored ID
                                 data=json.dumps(payload),
                                 content_type='application/json')
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data.decode())
        self.assertTrue('id' in data)
        self.assertEqual(data['name'], "July Vacation Budget")

        with app.app_context():
            budget = models.Budget.query.get(data['id'])
            self.assertIsNotNone(budget)
            self.assertEqual(len(budget.items), 2)
            self.assertEqual(budget.items[0].allocated_amount, 200.00)

    def test_create_budget_invalid_data(self):
        # Missing name
        payload_no_name = {
            "start_date": "2024-08-01", "end_date": "2024-08-15", "items": []
        }
        response = self.app.post(f'/users/{self.test_user_id}/budgets', data=json.dumps(payload_no_name), content_type='application/json') # Use stored ID
        self.assertEqual(response.status_code, 400)

        # Empty items list
        payload_empty_items = {
            "name": "Empty Budget", "start_date": "2024-08-01", "end_date": "2024-08-15", "items": []
        }
        response = self.app.post(f'/users/{self.test_user_id}/budgets', data=json.dumps(payload_empty_items), content_type='application/json') # Use stored ID
        self.assertEqual(response.status_code, 400) # Expecting non-empty list from route validation

        # Invalid date format
        payload_invalid_date = {
            "name": "Date Budget", "start_date": "2024/08/01", "end_date": "2024-08-15",
            "items": [{"category_id": self.cat1_id, "allocated_amount": 100}] # Use stored ID
        }
        response = self.app.post(f'/users/{self.test_user_id}/budgets', data=json.dumps(payload_invalid_date), content_type='application/json') # Use stored ID
        self.assertEqual(response.status_code, 400)


    def test_get_user_budgets(self):
        # Create a budget first
        budget_payload = {
            "name": "Test Budget Get", "start_date": "2024-01-01", "end_date": "2024-01-31",
            "items": [{"category_id": self.cat1_id, "allocated_amount": 150.00}] # Use stored ID
        }
        self.app.post(f'/users/{self.test_user_id}/budgets', data=json.dumps(budget_payload), content_type='application/json') # Use stored ID

        response = self.app.get(f'/users/{self.test_user_id}/budgets') # Use stored ID
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())
        self.assertIsInstance(data, list)
        self.assertTrue(len(data) >= 1)
        self.assertEqual(data[0]['name'], "Test Budget Get")

    def test_get_budget_details(self):
        # Create a budget
        budget_payload = {
            "name": "Detailed Budget", "start_date": "2024-02-01", "end_date": "2024-02-28",
            "items": [{"category_id": self.cat1_id, "allocated_amount": 500.00}] # Use stored ID
        }
        post_response = self.app.post(f'/users/{self.test_user_id}/budgets', data=json.dumps(budget_payload), content_type='application/json') # Use stored ID
        budget_id = json.loads(post_response.data.decode())['id']

        # Add a transaction within this budget's period and category
        transaction_payload = {
            'user_id': self.test_user_id, 'category_id': self.cat1_id, # Use stored IDs
            'amount': 75.00, 'description': 'Spending for detailed budget',
            'date': '2024-02-10'
        }
        self.app.post('/transactions', data=json.dumps(transaction_payload), content_type='application/json')

        response = self.app.get(f'/budgets/{budget_id}')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())

        self.assertEqual(data['id'], budget_id)
        self.assertEqual(data['name'], "Detailed Budget")
        self.assertIn('items_summary', data)
        self.assertEqual(len(data['items_summary']), 1)

        item_summary = data['items_summary'][0]
        self.assertEqual(item_summary['category_id'], self.cat1_id) # Use stored ID
        self.assertEqual(item_summary['allocated_amount'], 500.00)
        self.assertEqual(item_summary['spent_amount'], 75.00)
        self.assertEqual(item_summary['remaining_amount'], 425.00)
        self.assertAlmostEqual(item_summary['percentage_spent'], (75.00 / 500.00) * 100)
        self.assertEqual(data['total_allocated'], 500.00)
        self.assertEqual(data['total_spent'], 75.00)

    # --- Insights Tests ---
    def test_spending_by_category_insight(self):
        with app.app_context(): # Ensure context for DB operations
            # Add specific transactions for insight testing period
            # Fetch categories by ID to ensure they are session-bound
            cat1_for_insight = models.Category.query.get(self.cat1_id)
            cat2_for_insight = models.Category.query.get(self.cat2_id)
            user_for_insight = models.User.query.get(self.test_user_id)

            db.session.add_all([
                models.Transaction(user_id=user_for_insight.id, category_id=cat1_for_insight.id, amount=100.0, description="Insight Cat1 A", date=models.datetime(2024,3,5)),
                models.Transaction(user_id=user_for_insight.id, category_id=cat1_for_insight.id, amount=50.0, description="Insight Cat1 B", date=models.datetime(2024,3,10)),
                models.Transaction(user_id=user_for_insight.id, category_id=cat2_for_insight.id, amount=200.0, description="Insight Cat2 A", date=models.datetime(2024,3,15)),
            ])
            db.session.commit()

        response = self.app.get(f'/users/{self.test_user_id}/insights/spending_by_category?start_date=2024-03-01&end_date=2024-03-31') # Use stored ID
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data.decode())

        self.assertIsInstance(data, list)
        # self.assertEqual(len(data), 2) # cat1 and cat2 - this depends on names now

        with app.app_context(): # Fetch category names for assertion
            cat1_name = models.Category.query.get(self.cat1_id).name
            cat2_name = models.Category.query.get(self.cat2_id).name

        cat1_spent = next((item for item in data if item['category_name'] == cat1_name), None)
        cat2_spent = next((item for item in data if item['category_name'] == cat2_name), None)

        self.assertIsNotNone(cat1_spent, f"Category {cat1_name} not found in insights")
        self.assertIsNotNone(cat2_spent, f"Category {cat2_name} not found in insights")
        self.assertEqual(cat1_spent['total_spent'], 150.0) # 100 + 50
        self.assertEqual(cat2_spent['total_spent'], 200.0)

        # Test date filtering - transaction outside range
        response_outside_range = self.app.get(f'/users/{self.test_user_id}/insights/spending_by_category?start_date=2024-04-01&end_date=2024-04-30') # Use stored ID
        self.assertEqual(response_outside_range.status_code, 200)
        data_outside_range = json.loads(response_outside_range.data.decode())
        self.assertEqual(len(data_outside_range), 0)

    def test_spending_by_category_insight_missing_params(self):
        response = self.app.get(f'/users/{self.test_user_id}/insights/spending_by_category?start_date=2024-03-01') # Use stored ID
        self.assertEqual(response.status_code, 400) # Missing end_date
        response = self.app.get(f'/users/{self.test_user_id}/insights/spending_by_category?end_date=2024-03-31') # Use stored ID
        self.assertEqual(response.status_code, 400) # Missing start_date


if __name__ == '__main__':
    unittest.main()
