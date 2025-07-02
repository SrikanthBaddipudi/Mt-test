# budget_tracker/backend/routes.py
from flask import jsonify, request
from . import app, db # Import app and db from backend/__init__.py
from .models import User, Category, Budget, BudgetItem, Transaction
from datetime import datetime

@app.route('/')
def index():
    return jsonify(message="Welcome to the Budget Tracker API!")

# --- Category Routes ---
@app.route('/categories', methods=['POST'])
def add_category():
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify(error="Category name is required"), 400

    existing_category = Category.query.filter_by(name=data['name']).first()
    if existing_category:
        return jsonify(error="Category already exists"), 409

    new_category = Category(name=data['name'])
    db.session.add(new_category)
    db.session.commit()
    return jsonify(id=new_category.id, name=new_category.name), 201

@app.route('/categories', methods=['GET'])
def get_categories():
    categories = Category.query.all()
    return jsonify([{'id': cat.id, 'name': cat.name} for cat in categories])

@app.route('/categories/<int:category_id>', methods=['GET'])
def get_category(category_id):
    category = Category.query.get_or_404(category_id)
    return jsonify({'id': category.id, 'name': category.name})

@app.route('/categories/<int:category_id>', methods=['PUT'])
def update_category(category_id):
    category = Category.query.get_or_404(category_id)
    data = request.get_json()
    if not data or not data.get('name'):
        return jsonify(error="Category name is required"), 400

    existing_category = Category.query.filter(Category.name == data['name'], Category.id != category_id).first()
    if existing_category:
        return jsonify(error="Another category with this name already exists"), 409

    category.name = data['name']
    db.session.commit()
    return jsonify({'id': category.id, 'name': category.name})

@app.route('/categories/<int:category_id>', methods=['DELETE'])
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)
    # Consider implications: what happens to transactions/budgets using this category?
    # For now, we'll delete. In a real app, you might archive or prevent deletion if in use.
    db.session.delete(category)
    db.session.commit()
    return jsonify(message="Category deleted successfully"), 200


# --- Transaction Routes ---
@app.route('/transactions', methods=['POST'])
def add_transaction():
    data = request.get_json()
    required_fields = ['user_id', 'category_id', 'amount']
    if not all(field in data for field in required_fields):
        return jsonify(error=f"Missing fields. Required: {', '.join(required_fields)}"), 400

    # Validate user and category existence
    User.query.get_or_404(data['user_id'])
    Category.query.get_or_404(data['category_id'])

    try:
        amount = float(data['amount'])
    except ValueError:
        return jsonify(error="Invalid amount format"), 400

    date_str = data.get('date')
    transaction_date = datetime.utcnow()
    if date_str:
        try:
            transaction_date = datetime.strptime(date_str, '%Y-%m-%dT%H:%M:%S.%fZ') # ISO format
        except ValueError:
            try:
                transaction_date = datetime.strptime(date_str, '%Y-%m-%d') # Date only format
            except ValueError:
                return jsonify(error="Invalid date format. Use YYYY-MM-DD or ISO format."), 400

    new_transaction = Transaction(
        user_id=data['user_id'],
        category_id=data['category_id'],
        amount=amount,
        description=data.get('description'),
        date=transaction_date
    )
    db.session.add(new_transaction)
    db.session.commit()
    return jsonify(id=new_transaction.id, message="Transaction added successfully"), 201

@app.route('/transactions', methods=['GET'])
def get_transactions():
    # Add filtering by user_id, category_id, date range etc.
    user_id = request.args.get('user_id', type=int)
    if not user_id:
        return jsonify(error="user_id parameter is required"), 400

    transactions = Transaction.query.filter_by(user_id=user_id).all()
    return jsonify([{
        'id': t.id,
        'user_id': t.user_id,
        'category_id': t.category_id,
        'category_name': t.category.name, # Assuming relationship loads category
        'amount': t.amount,
        'date': t.date.isoformat(),
        'description': t.description
    } for t in transactions])

@app.route('/transactions/<int:transaction_id>', methods=['GET'])
def get_transaction(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    return jsonify({
        'id': transaction.id,
        'user_id': transaction.user_id,
        'category_id': transaction.category_id,
        'category_name': transaction.category.name,
        'amount': transaction.amount,
        'date': transaction.date.isoformat(),
        'description': transaction.description
    })

@app.route('/transactions/<int:transaction_id>', methods=['PUT'])
def update_transaction(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    data = request.get_json()

    if 'category_id' in data:
        Category.query.get_or_404(data['category_id']) # Validate category
        transaction.category_id = data['category_id']
    if 'amount' in data:
        try:
            transaction.amount = float(data['amount'])
        except ValueError:
            return jsonify(error="Invalid amount format"), 400
    if 'description' in data:
        transaction.description = data['description']
    if 'date' in data:
        try:
            transaction.date = datetime.strptime(data['date'], '%Y-%m-%dT%H:%M:%S.%fZ')
        except ValueError:
             try:
                transaction.date = datetime.strptime(data['date'], '%Y-%m-%d')
             except ValueError:
                return jsonify(error="Invalid date format. Use YYYY-MM-DD or ISO format."), 400

    db.session.commit()
    return jsonify(id=transaction.id, message="Transaction updated successfully")

@app.route('/transactions/<int:transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    transaction = Transaction.query.get_or_404(transaction_id)
    db.session.delete(transaction)
    db.session.commit()
    return jsonify(message="Transaction deleted successfully"), 200


# --- User Routes (Basic - expand as needed) ---
@app.route('/users', methods=['POST'])
def add_user():
    data = request.get_json()
    if not data or not data.get('username') or not data.get('email'):
        return jsonify(error="Username and email are required"), 400

    if User.query.filter_by(username=data['username']).first():
        return jsonify(error="Username already exists"), 409
    if User.query.filter_by(email=data['email']).first():
        return jsonify(error="Email already exists"), 409

    new_user = User(username=data['username'], email=data['email'])
    # Add password handling in a real app
    db.session.add(new_user)
    db.session.commit()
    return jsonify(id=new_user.id, username=new_user.username, email=new_user.email), 201

@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    user = User.query.get_or_404(user_id)
    return jsonify(id=user.id, username=user.username, email=user.email)

# --- Budget Routes ---
# (To be implemented in a similar fashion)
# POST /users/<user_id>/budgets - Create a new budget for a user
# GET /users/<user_id>/budgets - Get all budgets for a user (active/current budget perhaps)
# GET /budgets/<budget_id> - Get a specific budget (including its items and spent amounts)
# PUT /budgets/<budget_id> - Update a budget (e.g., name, date range, items)
# DELETE /budgets/<budget_id> - Delete a budget
# POST /budgets/<budget_id>/items - Add/update a budget item (category, amount) to a budget
# DELETE /budget-items/<item_id> - Delete a budget item


# --- Budget Routes ---
@app.route('/users/<int:user_id>/budgets', methods=['POST'])
def create_budget(user_id):
    User.query.get_or_404(user_id) # Ensure user exists
    data = request.get_json()
    required_fields = ['name', 'start_date', 'end_date', 'items']
    if not all(field in data for field in required_fields):
        return jsonify(error=f"Missing fields. Required: {', '.join(required_fields)}"), 400
    if not isinstance(data['items'], list) or not data['items']:
        return jsonify(error="'items' must be a non-empty list of {'category_id': id, 'allocated_amount': amount}"), 400

    try:
        start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
        end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
    except ValueError:
        return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    if start_date >= end_date:
        return jsonify(error="Start date must be before end date."), 400

    # Check for overlapping budgets for the same user (optional, based on requirements)
    # existing_budget = Budget.query.filter(
    #     Budget.user_id == user_id,
    #     Budget.start_date < end_date,
    #     Budget.end_date > start_date
    # ).first()
    # if existing_budget:
    #     return jsonify(error=f"An overlapping budget ('{existing_budget.name}') already exists for these dates."), 409


    new_budget = Budget(
        name=data['name'],
        user_id=user_id,
        start_date=start_date,
        end_date=end_date
    )
    # It's generally safer to add the parent object to the session first,
    # then append children, then commit once.
    # db.session.add(new_budget)
    # db.session.flush() # Assigns an ID to new_budget without full commit

    budget_items_list = []
    category_ids_in_budget = set()

    for item_data in data['items']:
        if not all(k in item_data for k in ('category_id', 'allocated_amount')):
            return jsonify(error="Each budget item must have 'category_id' and 'allocated_amount'"), 400

        category_id = item_data['category_id']
        Category.query.get_or_404(category_id) # Validate category

        if category_id in category_ids_in_budget:
            return jsonify(error=f"Duplicate category_id {category_id} in budget items. Each category should appear once."), 400
        category_ids_in_budget.add(category_id)

        try:
            allocated_amount = float(item_data['allocated_amount'])
            if allocated_amount < 0: raise ValueError("Amount cannot be negative")
        except ValueError:
            return jsonify(error=f"Invalid allocated_amount for category_id {category_id}"), 400

        budget_item = BudgetItem(
            budget=new_budget, # Associate with the budget
            category_id=category_id,
            allocated_amount=allocated_amount
        )
        budget_items_list.append(budget_item)

    if not budget_items_list: # Should be caught by earlier check on data['items']
        return jsonify(error="Budget must contain at least one item."), 400

    db.session.add(new_budget) # Add parent
    db.session.add_all(budget_items_list) # Add all children
    db.session.commit()

    return jsonify(id=new_budget.id, name=new_budget.name, message="Budget created successfully"), 201


@app.route('/users/<int:user_id>/budgets', methods=['GET'])
def get_user_budgets(user_id):
    User.query.get_or_404(user_id)
    # Optional: filter by active dates, e.g., current_date between start_date and end_date
    current_date_str = request.args.get('current_date') # e.g. "YYYY-MM-DD"
    active_only = request.args.get('active', type=lambda v: v.lower() == 'true')


    query = Budget.query.filter_by(user_id=user_id)

    if active_only:
        current_date = datetime.utcnow().date()
        if current_date_str:
            try:
                current_date = datetime.strptime(current_date_str, '%Y-%m-%d').date()
            except ValueError:
                return jsonify(error="Invalid current_date format. Use YYYY-MM-DD."), 400
        query = query.filter(Budget.start_date <= current_date, Budget.end_date >= current_date)

    budgets = query.order_by(Budget.start_date.desc()).all()

    result = []
    for budget_obj in budgets: # Renamed to avoid conflict with 'budget' module/package
        items_data = [{
            'id': item.id,
            'category_id': item.category_id,
            'category_name': item.category.name, # Assumes eager/correct loading
            'allocated_amount': item.allocated_amount
        } for item in budget_obj.items]
        result.append({
            'id': budget_obj.id,
            'name': budget_obj.name,
            'user_id': budget_obj.user_id,
            'start_date': budget_obj.start_date.isoformat(),
            'end_date': budget_obj.end_date.isoformat(),
            'items': items_data
        })
    return jsonify(result)

@app.route('/budgets/<int:budget_id>', methods=['GET'])
def get_budget_details(budget_id):
    budget_obj = Budget.query.options(db.joinedload(Budget.items).joinedload(BudgetItem.category)).get_or_404(budget_id)

    # Calculate spent amount for each budget item category within the budget period
    budget_items_details = []
    for item in budget_obj.items:
        # Ensure date objects are used for comparison if Transaction.date is DateTime
        start_datetime = datetime.combine(budget_obj.start_date, datetime.min.time())
        end_datetime = datetime.combine(budget_obj.end_date, datetime.max.time())

        spent_query = db.session.query(db.func.sum(Transaction.amount)).filter(
            Transaction.user_id == budget_obj.user_id,
            Transaction.category_id == item.category_id,
            Transaction.date >= start_datetime, # Compare with datetime
            Transaction.date <= end_datetime    # Compare with datetime
        ).scalar()
        spent_amount = spent_query or 0.0

        budget_items_details.append({
            'budget_item_id': item.id,
            'category_id': item.category_id,
            'category_name': item.category.name,
            'allocated_amount': item.allocated_amount,
            'spent_amount': spent_amount,
            'remaining_amount': item.allocated_amount - spent_amount,
            'percentage_spent': (spent_amount / item.allocated_amount * 100) if item.allocated_amount > 0 else 0
        })

    return jsonify({
        'id': budget_obj.id,
        'name': budget_obj.name,
        'user_id': budget_obj.user_id,
        'start_date': budget_obj.start_date.isoformat(),
        'end_date': budget_obj.end_date.isoformat(),
            'items_summary': sorted(budget_items_details, key=lambda x: x['category_name']), # Sort for consistent display
            'total_allocated': sum(item['allocated_amount'] for item in budget_items_details),
            'total_spent': sum(item['spent_amount'] for item in budget_items_details)
    })

# --- Insights Routes ---
@app.route('/users/<int:user_id>/insights/spending_by_category', methods=['GET'])
def spending_by_category_insight(user_id):
    User.query.get_or_404(user_id)

    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')

    if not start_date_str or not end_date_str:
        return jsonify(error="start_date and end_date parameters are required (YYYY-MM-DD)"), 400

    try:
        start_date = datetime.strptime(start_date_str, '%Y-%m-%d')
        # For end_date, include the whole day
        end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(hour=23, minute=59, second=59)
    except ValueError:
        return jsonify(error="Invalid date format. Use YYYY-MM-DD."), 400

    if start_date >= end_date:
        return jsonify(error="Start date must be before end date."), 400

    spending_data = db.session.query(
        Category.name,
        db.func.sum(Transaction.amount).label('total_spent')
    ).join(Transaction, Category.id == Transaction.category_id)\
     .filter(
        Transaction.user_id == user_id,
        Transaction.date >= start_date,
        Transaction.date <= end_date
    ).group_by(Category.name)\
     .order_by(db.desc('total_spent'))\
     .all()

    result = [{'category_name': row[0], 'total_spent': row[1]} for row in spending_data]
    return jsonify(result)


# TODO: Add PUT /budgets/<budget_id> to update budget (name, dates, items)
# TODO: Add DELETE /budgets/<budget_id>
# TODO: Add POST /budgets/<budget_id>/items (maybe merge with PUT budget for simplicity or have separate)
# TODO: Add PUT /budget-items/<item_id>
# TODO: Add DELETE /budget-items/<item_id>


# --- Helper to create DB tables (for development) ---
@app.cli.command('init-db')
def init_db_command():
    """Creates the database tables."""
    from . import create_tables # Import from backend/__init__.py
    create_tables()
    print('Initialized the database.')

@app.cli.command('seed-db')
def seed_db_command():
    """Seeds the database with initial data."""
    with app.app_context():
        db.drop_all() # Reset database
        db.create_all()

        # Create a default user
        if not User.query.filter_by(username='testuser').first():
            test_user = User(username='testuser', email='test@example.com')
            db.session.add(test_user)
            db.session.commit() # Commit to get user ID
            print(f"Created user: {test_user.username} with ID {test_user.id}")
        else:
            test_user = User.query.filter_by(username='testuser').first()

        # Create some categories
        categories_data = ["Groceries", "Rent", "Utilities", "Transport", "Entertainment", "Healthcare", "Savings"]
        created_categories = {}
        for cat_name in categories_data:
            if not Category.query.filter_by(name=cat_name).first():
                category = Category(name=cat_name)
                db.session.add(category)
                created_categories[cat_name] = category
            else:
                created_categories[cat_name] = Category.query.filter_by(name=cat_name).first()
        db.session.commit() # Commit categories to get their IDs
        print(f"Created/found categories: {list(created_categories.keys())}")

        # Create some transactions for the test user
        if test_user and created_categories:
            transactions_data = [
                {'category_name': "Groceries", 'amount': 50.00, 'description': "Weekly shopping"},
                {'category_name': "Transport", 'amount': 25.50, 'description': "Bus pass"},
                {'category_name': "Entertainment", 'amount': 70.00, 'description': "Cinema tickets"},
                {'category_name': "Groceries", 'amount': 30.25, 'description': "Milk and bread"},
            ]
            for trans_data in transactions_data:
                category = created_categories.get(trans_data['category_name'])
                if category:
                    transaction = Transaction(
                        user_id=test_user.id,
                        category_id=category.id,
                        amount=trans_data['amount'],
                        description=trans_data['description'],
                        date=datetime.utcnow()
                    )
                    db.session.add(transaction)
            db.session.commit()
            print(f"Added sample transactions for user {test_user.username}")

        print('Database seeded with initial data.')
