
import csv
import math
from pathlib import Path

# File location and application settings
MENU_FILE = Path(__file__).resolve().parent / "menu.csv"
ADMIN_PASSWORD = "admin123"
GST_RATE = 0.05

VALID_CATEGORIES = [
    "Beverages",
    "Snacks",
    "Desserts",
    "Healthy"
]


class OutOfStockError(Exception):
    """Handle situations where requested quantity exceeds stock."""
    pass


class BarItem:
    """Store menu item details and manage its stock."""

    def __init__(self, code, name, category, price, stock):
        self.code = code
        self.name = name
        self.category = category
        self.price = price
        self.stock = stock

    def reduce_stock(self, quantity):
        """Reduce stock after checking available quantity."""
        if quantity > self.stock:
            raise OutOfStockError(
                f"Not enough stock for {self.name}."
            )

        self.stock -= quantity


class Cart:
    """Manage customer cart items and calculate totals."""

    def __init__(self):
        self.items = {}

    def add_item(self, item, quantity):
        """Add an item or increase its existing quantity."""
        new_quantity = self.items.get(item.code, 0) + quantity

        if new_quantity > item.stock:
            raise OutOfStockError(
                f"Only {item.stock} units of {item.name} are available."
            )

        self.items[item.code] = new_quantity

    def remove_item(self, code):
        """Remove an item completely from the cart."""
        if code not in self.items:
            print("Item not found in cart.")
            return

        del self.items[code]
        print("Item removed successfully.")

    def calculate_subtotal(self, menu):
        """Calculate subtotal after applying free beverage units."""
        subtotal = 0.0

        for code, quantity in self.items.items():
            item = menu[code]

            free_units = (
                quantity // 3
                if item.category == "Beverages"
                else 0
            )

            paid_units = quantity - free_units
            subtotal += paid_units * item.price

        return round(subtotal, 2)


class JuiceBar:
    """Manage the menu, staff operations and customer orders."""

    def __init__(self):
        self.menu = {}
        self.next_order_number = 1001
        self.load_menu()

    def load_menu(self):
        """Load menu items from menu.csv."""
        try:
            with MENU_FILE.open(
                "r", newline="", encoding="utf-8-sig"
            ) as file:

                reader = csv.DictReader(file)

                if not reader.fieldnames:
                    print("menu.csv is empty.")
                    return

                reader.fieldnames = [
                    name.strip() for name in reader.fieldnames
                ]

                required = {
                    "code", "name", "category", "price", "stock"
                }

                if not required.issubset(set(reader.fieldnames)):
                    print("Invalid menu.csv header.")
                    return

                for row_number, row in enumerate(reader, start=2):
                    try:
                        code = row["code"].strip().upper()
                        name = row["name"].strip()
                        category = row["category"].strip().title()
                        price = float(row["price"])
                        stock = int(row["stock"])

                        if not code or not name:
                            raise ValueError("Code and name cannot be blank.")

                        if category not in VALID_CATEGORIES:
                            raise ValueError("Invalid category.")

                        if not math.isfinite(price) or price <= 0:
                            raise ValueError("Price must be above zero.")

                        if stock < 0:
                            raise ValueError("Stock cannot be negative.")

                        if code in self.menu:
                            raise ValueError("Duplicate item code.")

                        self.menu[code] = BarItem(
                            code, name, category, price, stock
                        )

                    except (ValueError, TypeError, AttributeError) as error:
                        print(f"Invalid CSV row {row_number}: {error}")

        except FileNotFoundError:
            print("menu.csv not found. Starting with an empty menu.")

    def save_menu(self):
        """Save all menu items to menu.csv."""
        with MENU_FILE.open(
            "w", newline="", encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "code", "name", "category", "price", "stock"
            ])

            for item in self.menu.values():
                writer.writerow([
                    item.code,
                    item.name,
                    item.category,
                    f"{item.price:.2f}",
                    item.stock
                ])

    def view_menu(self):
        """Display all available menu items and stock."""
        print("\n========== SIPSTOP MENU ==========")

        print(
            f"{'Code':<8}{'Name':<23}"
            f"{'Category':<14}{'Price':>9}  Stock"
        )

        print("-" * 65)

        if not self.menu:
            print("No menu items available.")

        for item in self.menu.values():
            stock_text = (
                "Out of stock"
                if item.stock == 0
                else str(item.stock)
            )

            print(
                f"{item.code:<8}{item.name:<23}"
                f"{item.category:<14}"
                f"{item.price:>9.2f}  {stock_text}"
            )

        print("=" * 65)

    def search_menu(self, keyword):
        """Search items by partial name without case sensitivity."""
        keyword = keyword.strip().lower()

        return [
            item for item in self.menu.values()
            if keyword in item.name.lower()
        ]

    def add_menu_item(self):
        """Allow staff to add a new menu item."""
        code = read_nonblank("Enter item code: ").upper()

        if code in self.menu:
            print("Item code already exists.")
            return

        name = read_nonblank("Enter item name: ")

        print("Categories:", ", ".join(VALID_CATEGORIES))

        while True:
            category = read_nonblank("Enter category: ").title()

            if category in VALID_CATEGORIES:
                break

            print("Invalid category. Try again.")

        price = read_float(
            "Enter price: ", minimum=0, exclusive=True
        )

        stock = read_int("Enter stock: ", minimum=0)

        self.menu[code] = BarItem(
            code, name, category, price, stock
        )

        self.save_menu()
        print("Item added successfully. Menu saved.")

    def update_menu_item(self):
        """Allow staff to update price or stock."""
        code = read_nonblank("Enter item code: ").upper()

        item = self.menu.get(code)

        if item is None:
            print("Item code not found.")
            return

        print("\n1. Update price")
        print("2. Update stock")

        choice = read_choice(
            "Enter choice: ", ("1", "2")
        )

        if choice == "1":
            item.price = read_float(
                "Enter new price: ",
                minimum=0,
                exclusive=True
            )

        else:
            item.stock = read_int(
                "Enter new stock: ", minimum=0
            )

        self.save_menu()
        print("Item updated and menu saved.")

    def staff_menu(self):
        """Authenticate staff and display staff operations."""
        password = input("Enter staff password: ").strip()

        if password != ADMIN_PASSWORD:
            print("Incorrect password. Returning to main menu.")
            return

        while True:
            print("\n========== STAFF MENU ==========")
            print("1. View menu")
            print("2. Add item")
            print("3. Update price or stock")
            print("4. Back to main menu")

            choice = read_choice(
                "Enter choice: ", ("1", "2", "3", "4")
            )

            if choice == "1":
                self.view_menu()

            elif choice == "2":
                self.add_menu_item()

            elif choice == "3":
                self.update_menu_item()

            else:
                break

    def show_cart(self, cart):
        """Display cart items and subtotal."""
        print("\n========== YOUR CART ==========")

        if not cart.items:
            print("Your cart is empty.")
            return

        for code, quantity in cart.items.items():
            item = self.menu[code]

            free_units = (
                quantity // 3
                if item.category == "Beverages"
                else 0
            )

            paid_units = quantity - free_units
            amount = round(paid_units * item.price, 2)

            free_text = (
                f" ({free_units} free)"
                if free_units else ""
            )

            print(
                f"{item.name}: {quantity} x "
                f"{item.price:.2f}{free_text} = {amount:.2f}"
            )

        print(
            f"Subtotal: {cart.calculate_subtotal(self.menu):.2f}"
        )

    def add_to_cart(self, cart):
        """Add an item and quantity to the customer cart."""
        code = read_nonblank("Item code: ").upper()

        item = self.menu.get(code)

        if item is None:
            print("Item code not found.")
            return

        if item.stock == 0:
            print(f"Sorry, {item.name} is out of stock.")
            return

        quantity = read_int("Quantity: ", minimum=1)

        try:
            cart.add_item(item, quantity)

            print(
                f"Added {quantity} x {item.name} to your cart."
            )

        except OutOfStockError as error:
            print(error)

    def remove_from_cart(self, cart):
        """Remove a selected item from the customer cart."""
        if not cart.items:
            print("Your cart is empty.")
            return

        code = read_nonblank(
            "Enter item code to remove: "
        ).upper()

        cart.remove_item(code)

    def place_order(self, cart):
        """Print the bill, deduct stock and save the menu."""
        if not cart.items:
            print("Your cart is empty. Add items first.")
            return

        # Check every item before deducting any stock.
        for code, quantity in cart.items.items():
            item = self.menu[code]

            if quantity > item.stock:
                raise OutOfStockError(
                    f"Not enough stock for {item.name}."
                )

        subtotal = cart.calculate_subtotal(self.menu)
        gst = round(subtotal * GST_RATE, 2)
        grand_total = round(subtotal + gst, 2)

        print("\n" + "-" * 50)
        print("              SIPSTOP BILL")
        print("-" * 50)

        print(f"Order No: {self.next_order_number}")
        print("-" * 50)

        for code, quantity in cart.items.items():
            item = self.menu[code]

            free_units = (
                quantity // 3
                if item.category == "Beverages"
                else 0
            )

            paid_units = quantity - free_units
            amount = round(paid_units * item.price, 2)

            free_text = (
                f" ({free_units} free)"
                if free_units else ""
            )

            print(
                f"{item.name:<18} "
                f"{quantity} x {item.price:.2f}"
                f"{free_text:<12} {amount:>8.2f}"
            )

        print("-" * 50)
        print(f"{'Subtotal':<38}{subtotal:>10.2f}")
        print(f"{'GST (5%)':<38}{gst:>10.2f}")
        print("-" * 50)
        print(f"{'Grand Total':<38}{grand_total:>10.2f}")
        print("-" * 50)

        print("Thank you! Enjoy your order.")

        # Free drinks also reduce stock.
        for code, quantity in cart.items.items():
            self.menu[code].reduce_stock(quantity)

        self.save_menu()

        self.next_order_number += 1
        cart.items.clear()

    def customer_menu(self):
        """Display customer options and handle shopping activities."""
        cart = Cart()

        while True:
            print("\n========== CUSTOMER MENU ==========")
            print("1. View menu")
            print("2. Search items")
            print("3. Add to cart")
            print("4. View cart")
            print("5. Remove from cart")
            print("6. Place order")
            print("7. Back")

            choice = read_choice(
                "Enter choice: ",
                ("1", "2", "3", "4", "5", "6", "7")
            )

            if choice == "1":
                self.view_menu()

            elif choice == "2":
                keyword = read_nonblank("Search name: ")
                results = self.search_menu(keyword)

                if results:
                    for item in results:
                        stock_text = (
                            "Out of stock"
                            if item.stock == 0
                            else str(item.stock)
                        )

                        print(
                            f"{item.code} | {item.name} | "
                            f"{item.category} | "
                            f"{item.price:.2f} | {stock_text}"
                        )
                else:
                    print("No matching items found.")

            elif choice == "3":
                self.add_to_cart(cart)

            elif choice == "4":
                self.show_cart(cart)

            elif choice == "5":
                self.remove_from_cart(cart)

            elif choice == "6":
                try:
                    self.place_order(cart)

                except OutOfStockError as error:
                    print(error)

            else:
                break

    def run(self):
        """Display the main menu until the user chooses Exit."""
        print("\n========== SIPSTOP ==========")

        while True:
            print("\n1. Staff")
            print("2. Customer")
            print("3. Exit")

            choice = read_choice(
                "Enter choice: ", ("1", "2", "3")
            )

            if choice == "1":
                self.staff_menu()

            elif choice == "2":
                self.customer_menu()

            else:
                print("Thank you for visiting SipStop!")
                break


def read_nonblank(prompt):
    """Keep asking until the user enters non-blank text."""
    while True:
        value = input(prompt).strip()

        if value:
            return value

        print("This field cannot be blank. Try again.")


def read_int(prompt, minimum=None):
    """Read a whole number and handle invalid input."""
    while True:
        try:
            value = int(input(prompt).strip())

            if minimum is not None and value < minimum:
                print(
                    f"Enter a whole number greater than "
                    f"or equal to {minimum}."
                )
                continue

            return value

        except ValueError:
            print("Please enter a whole number.")


def read_float(prompt, minimum=None, exclusive=False):
    """Read a valid decimal number and handle invalid input."""
    while True:
        try:
            value = float(input(prompt).strip())

            if not math.isfinite(value):
                print("Please enter a valid finite number.")
                continue

            invalid = (
                minimum is not None
                and (
                    value <= minimum
                    if exclusive
                    else value < minimum
                )
            )

            if invalid:
                operator = (
                    "greater than"
                    if exclusive
                    else "at least"
                )

                print(
                    f"Enter a number {operator} {minimum}."
                )
                continue

            return value

        except ValueError:
            print("Please enter a valid number.")


def read_choice(prompt, allowed):
    """Repeat until the user selects a valid menu option."""
    while True:
        choice = input(prompt).strip()

        if choice in allowed:
            return choice

        print("Invalid choice. Please try again.")


if __name__ == "__main__":
    app = JuiceBar()
    app.run()
 