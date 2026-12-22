"""
The restaurant's data as its server PC sends it (see the desktop's CloudSync.cs). Every row belongs to a restaurant
and keeps the desktop's own id in `sid`; links between rows are by those ids (`*_sid`), exactly as on the desktop.
Codes for choices are the desktop's enum numbers.
"""
from django.db import models

from apps.restaurants.models import Restaurant

MONEY = dict(max_digits=16, decimal_places=2)
QTY = dict(max_digits=16, decimal_places=3)
COST = dict(max_digits=16, decimal_places=4)
PCT = dict(max_digits=6, decimal_places=2)


class OrderStatus(models.IntegerChoices):
    OPEN = 0
    SENT_TO_KITCHEN = 1
    PAID = 2
    CANCELLED = 3


class OrderType(models.IntegerChoices):
    DINE_IN = 0, "DineIn"
    TAKEAWAY = 1, "Takeaway"
    DELIVERY = 2, "Delivery"


class PaymentMethod(models.IntegerChoices):
    CASH = 0, "Cash"
    CARD = 1, "Card"
    MIXED = 2, "Mixed"
    TRANSFER = 3, "Transfer"
    DEBT = 4, "Debt"  # desktop 1.4.32+: the customer pays later (port of PaymentMethod.Debt)
    DEPOSIT = 5, "Deposit"  # desktop 1.4.34+: paid from a booking's deposit (port of PaymentMethod.Deposit)


class StockMovementType(models.IntegerChoices):
    RECEIPT = 0
    SALE = 1
    WASTE = 2
    ADJUSTMENT = 3
    REFUND = 4  # desktop 1.4.33+: ingredients of refunded portions back into stock


class ReceiptStatus(models.IntegerChoices):
    DRAFT = 0
    POSTED = 1
    CANCELLED = 2


class Unit(models.IntegerChoices):
    PIECE = 0, "Piece"
    GRAM = 1, "Gram"
    MILLILITER = 2, "Milliliter"


class Synced(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    sid = models.IntegerField(help_text="Id in the restaurant's own database")

    class Meta:
        abstract = True
        constraints = []

    @classmethod
    def unique(cls, name):
        return models.UniqueConstraint(fields=["restaurant", "sid"], name=name)


class Role(Synced):
    name = models.CharField(max_length=60)

    class Meta:
        constraints = [Synced.unique("uniq_role")]


class Staff(Synced):
    full_name = models.CharField(max_length=120)
    role_sid = models.IntegerField()
    is_active = models.BooleanField(default=True)
    waiter_percent = models.DecimalField(default=0, **PCT)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [Synced.unique("uniq_staff")]


class Hall(Synced):
    name = models.CharField(max_length=80)
    waiter_percent = models.DecimalField(null=True, **PCT)

    class Meta:
        constraints = [Synced.unique("uniq_hall")]


class DiningTable(Synced):
    hall_sid = models.IntegerField()
    name = models.CharField(max_length=40)
    seats = models.IntegerField(default=4)
    waiter_percent = models.DecimalField(null=True, **PCT)

    class Meta:
        constraints = [Synced.unique("uniq_table")]


class Category(Synced):
    name_uz = models.CharField(max_length=120)
    name_ru = models.CharField(max_length=120)
    sort_order = models.IntegerField(default=0)

    class Meta:
        constraints = [Synced.unique("uniq_category")]


class Dish(Synced):
    category_sid = models.IntegerField()
    name_uz = models.CharField(max_length=160)
    name_ru = models.CharField(max_length=160)
    price = models.DecimalField(**MONEY)
    is_active = models.BooleanField(default=True)
    is_combo = models.BooleanField(default=False)

    class Meta:
        constraints = [Synced.unique("uniq_dish")]


class Ingredient(Synced):
    name = models.CharField(max_length=160)
    unit = models.IntegerField(choices=Unit.choices)
    quantity_on_hand = models.DecimalField(**QTY)
    min_quantity = models.DecimalField(**QTY)
    cost_per_unit = models.DecimalField(**COST)
    is_active = models.BooleanField(default=True)       # False = hidden in the restaurant (it has history, so it was not deleted)
    kind = models.IntegerField(default=0)               # 0 ingredient, 1 ready product

    class Meta:
        constraints = [Synced.unique("uniq_ingredient")]


class Warehouse(Synced):
    name = models.CharField(max_length=80)
    is_main = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [Synced.unique("uniq_warehouse")]


class Supplier(Synced):
    name = models.CharField(max_length=80)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [Synced.unique("uniq_supplier")]


class StockBalance(models.Model):
    """How much of one item lies in one warehouse (base unit). Sent whole every time, like the recipes."""
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE)
    warehouse_sid = models.IntegerField()
    ingredient_sid = models.IntegerField()
    quantity = models.DecimalField(**QTY)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["restaurant", "warehouse_sid", "ingredient_sid"], name="uniq_balance")]


class StockReceipt(Synced):
    """An arrival (prixod). Only posted and cancelled ones are sent."""
    date = models.DateTimeField()
    warehouse_sid = models.IntegerField()
    supplier_sid = models.IntegerField(null=True)
    invoice = models.CharField(max_length=60, null=True, blank=True)
    status = models.IntegerField(choices=ReceiptStatus.choices)
    posted_at = models.DateTimeField(null=True)
    cancelled_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [Synced.unique("uniq_receipt")]
        indexes = [models.Index(fields=["restaurant", "status", "date"], name="receipt_date_idx")]


class StockReceiptLine(Synced):
    receipt = models.ForeignKey(StockReceipt, on_delete=models.CASCADE, related_name="lines")
    ingredient_sid = models.IntegerField()
    quantity = models.DecimalField(**QTY)
    total = models.DecimalField(**MONEY)

    class Meta:
        constraints = [Synced.unique("uniq_receipt_line")]


class RecipeLine(Synced):
    dish_sid = models.IntegerField()
    ingredient_sid = models.IntegerField()
    quantity_per_portion = models.DecimalField(**QTY)

    class Meta:
        constraints = [Synced.unique("uniq_recipe")]


class Customer(Synced):
    phone = models.CharField(max_length=20)
    name = models.CharField(max_length=160, blank=True)
    address = models.CharField(max_length=300, null=True, blank=True)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [Synced.unique("uniq_customer")]


class Shift(Synced):
    opened_at = models.DateTimeField()
    closed_at = models.DateTimeField(null=True)
    opened_by_sid = models.IntegerField()
    closed_by_sid = models.IntegerField(null=True)
    opening_cash = models.DecimalField(**MONEY)
    counted_cash = models.DecimalField(null=True, **MONEY)
    note = models.TextField(null=True, blank=True)

    class Meta:
        constraints = [Synced.unique("uniq_shift")]


class Order(Synced):
    table_sid = models.IntegerField(null=True)
    waiter_sid = models.IntegerField()
    status = models.IntegerField(choices=OrderStatus.choices)
    created_at = models.DateTimeField()
    paid_at = models.DateTimeField(null=True)
    discount_percent = models.DecimalField(default=0, **PCT)
    payment_method = models.IntegerField(null=True, choices=PaymentMethod.choices)
    shift_sid = models.IntegerField(null=True)
    type = models.IntegerField(choices=OrderType.choices, default=OrderType.DINE_IN)
    customer_sid = models.IntegerField(null=True)
    delivery_fee = models.DecimalField(default=0, **MONEY)
    service_percent = models.DecimalField(default=0, **PCT)
    courier_sid = models.IntegerField(null=True)
    guests = models.IntegerField(null=True)
    waiter_percent = models.DecimalField(default=0, **PCT)
    waiter_earned = models.DecimalField(default=0, **MONEY)
    cancelled_at = models.DateTimeField(null=True)
    cancelled_by_sid = models.IntegerField(null=True)
    cancel_reason = models.CharField(max_length=200, null=True, blank=True)
    # desktop 1.4.27+: a paid order opened again / its payment changed / its bill cancelled (control page)
    reopen_count = models.IntegerField(default=0)
    payment_edit_count = models.IntegerField(default=0)
    bill_cancel_count = models.IntegerField(default=0)
    reopen_note = models.CharField(max_length=200, null=True, blank=True)

    class Meta:
        constraints = [Synced.unique("uniq_order")]
        indexes = [
            models.Index(fields=["restaurant", "status", "paid_at"], name="order_paid_idx"),
            models.Index(fields=["restaurant", "status", "cancelled_at"], name="order_cancel_idx"),
        ]


class OrderLine(Synced):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    dish_sid = models.IntegerField()
    quantity = models.IntegerField()
    unit_price = models.DecimalField(**MONEY)
    sent_to_kitchen = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True)
    ready_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [Synced.unique("uniq_line")]


class Payment(Synced):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    method = models.IntegerField(choices=PaymentMethod.choices)
    amount = models.DecimalField(**MONEY)
    created_at = models.DateTimeField()
    shift_sid = models.IntegerField(null=True)

    class Meta:
        constraints = [Synced.unique("uniq_payment")]
        indexes = [models.Index(fields=["restaurant", "shift_sid"], name="payment_shift_idx")]


class StockMovement(Synced):
    ingredient_sid = models.IntegerField()
    quantity = models.DecimalField(**QTY)
    type = models.IntegerField(choices=StockMovementType.choices)
    unit_cost = models.DecimalField(**COST)
    created_at = models.DateTimeField()
    order_sid = models.IntegerField(null=True)
    warehouse_sid = models.IntegerField(default=0)
    receipt_sid = models.IntegerField(null=True)

    class Meta:
        constraints = [Synced.unique("uniq_stock")]
        indexes = [models.Index(fields=["restaurant", "type", "order_sid"], name="stock_order_idx")]


class CashMovement(Synced):
    shift_sid = models.IntegerField()
    amount = models.DecimalField(**MONEY)
    created_at = models.DateTimeField()

    class Meta:
        constraints = [Synced.unique("uniq_cash")]


class KitchenNotice(Synced):
    order_sid = models.IntegerField()
    name_uz = models.CharField(max_length=160)
    name_ru = models.CharField(max_length=160)
    quantity = models.IntegerField()
    created_at = models.DateTimeField()

    class Meta:
        constraints = [Synced.unique("uniq_notice")]


class Refund(Synced):
    """Money given back for a paid order (desktop 1.4.33+), counted in the shift it was made in. Never changed."""
    order_sid = models.IntegerField()
    shift_sid = models.IntegerField()
    user_sid = models.IntegerField()
    created_at = models.DateTimeField()
    amount = models.DecimalField(**MONEY)
    method = models.IntegerField(choices=PaymentMethod.choices)   # cash, card, transfer, or debt (the debt goes down)
    customer_sid = models.IntegerField(null=True)
    reason = models.CharField(max_length=200, blank=True)
    return_to_stock = models.BooleanField(default=False)

    class Meta:
        constraints = [Synced.unique("uniq_refund")]
        indexes = [models.Index(fields=["restaurant", "created_at"], name="refund_date_idx")]


class DebtRepayment(Synced):
    """A customer paid back (part of) a debt (desktop 1.4.32+)."""
    customer_sid = models.IntegerField()
    amount = models.DecimalField(**MONEY)
    method = models.IntegerField(choices=PaymentMethod.choices)
    shift_sid = models.IntegerField()
    user_sid = models.IntegerField()
    created_at = models.DateTimeField()

    class Meta:
        constraints = [Synced.unique("uniq_repayment")]


class BookingMoneyKind(models.IntegerChoices):
    TAKEN = 0
    RETURNED = 1
    KEPT = 2


class BookingMoney(Synced):
    """A booking deposit taken, given back or kept (desktop 1.4.34+)."""
    booking_sid = models.IntegerField()
    kind = models.IntegerField(choices=BookingMoneyKind.choices)
    amount = models.DecimalField(**MONEY)
    method = models.IntegerField(null=True, choices=PaymentMethod.choices)
    shift_sid = models.IntegerField()
    user_sid = models.IntegerField()
    created_at = models.DateTimeField()

    class Meta:
        constraints = [Synced.unique("uniq_booking_money")]
