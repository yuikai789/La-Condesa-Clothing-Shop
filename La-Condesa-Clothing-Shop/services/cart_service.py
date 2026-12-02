from datetime import datetime, timedelta

from flask import current_app, session, url_for

from extensions import db
from models import Product, ProductColor, ProductSize
from utils.datetime_utils import utcnow


class CartError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def cart_key(product_id, size, color):
    return f'{product_id}_{size}_{color}'


class CartService:

    @property
    def max_quantity(self):
        return current_app.config.get('CART_MAX_QUANTITY', 10)

    def _ttl_minutes(self):
        return current_app.config.get('CART_TTL_MINUTES', 60)

    def get_cart(self):
        updated_at = session.get('cart_updated_at')
        expired = False
        if updated_at:
            try:
                expired = utcnow() - datetime.fromisoformat(updated_at) > timedelta(
                    minutes=self._ttl_minutes())
            except (TypeError, ValueError):
                expired = True

        if expired:
            session['cart'] = {}
            session.pop('cart_updated_at', None)

        cart = session.get('cart')
        if not isinstance(cart, dict):
            cart = {}
            session['cart'] = cart
        return cart

    def _save(self, cart):
        session['cart'] = cart
        session['cart_updated_at'] = utcnow().isoformat()
        session.modified = True

    def _parse_quantity(self, raw):
        try:
            quantity = int(raw)
        except (TypeError, ValueError):
            raise CartError('Cantidad inválida')
        if quantity <= 0:
            raise CartError('La cantidad debe ser mayor a cero')
        if quantity > self.max_quantity:
            raise CartError(f'La cantidad máxima por producto es {self.max_quantity}')
        return quantity

    def _get_product(self, product_id):
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            raise CartError('Datos de producto inválidos')

        product = db.session.get(Product, product_id)
        if not product:
            raise CartError('Producto no encontrado', 404)
        if not product.is_active:
            raise CartError('Producto no disponible')
        return product

    def _validate_variant(self, product, size, color, quantity):
        size_obj = ProductSize.query.filter_by(product_id=product.id, size=size).first()
        if not size_obj:
            raise CartError('Talla no disponible')
        if not ProductColor.query.filter_by(product_id=product.id, color=color).first():
            raise CartError('Color no disponible')
        if size_obj.available_quantity < quantity:
            raise CartError(f'Stock insuficiente. Disponible: {size_obj.available_quantity}')
        return size_obj

    def add_item(self, product_id, size, color, quantity):
        quantity = self._parse_quantity(quantity)
        product = self._get_product(product_id)
        cart = self.get_cart()

        key = cart_key(product.id, size, color)
        new_quantity = cart.get(key, {}).get('quantity', 0) + quantity
        if new_quantity > self.max_quantity:
            raise CartError(f'La cantidad máxima por producto es {self.max_quantity}')
        self._validate_variant(product, size, color, new_quantity)

        cart[key] = {
            'product_id': product.id,
            'size': size,
            'color': color,
            'quantity': new_quantity,
            'unit_price': float(product.base_price or 0),
        }
        self._save(cart)
        return self.snapshot(cart), 'Producto añadido al carrito', key

    def update_item(self, key, quantity):
        quantity = self._parse_quantity(quantity)
        cart = self.get_cart()
        if key not in cart:
            raise CartError('El producto no está en el carrito', 404)

        item = cart[key]
        product = self._get_product(item.get('product_id'))
        self._validate_variant(product, item.get('size'), item.get('color'), quantity)

        item['quantity'] = quantity
        item['unit_price'] = float(product.base_price or 0)
        cart[key] = item
        self._save(cart)
        return self.snapshot(cart), 'Carrito actualizado'

    def remove_item(self, key):
        cart = self.get_cart()
        cart.pop(key, None)
        self._save(cart)
        return self.snapshot(cart), 'Producto eliminado'

    def remove_items(self, keys):
        cart = self.get_cart()
        for key in keys:
            cart.pop(key, None)
        self._save(cart)
        return self.snapshot(cart), 'Productos no disponibles eliminados'

    def clear(self):
        self._save({})
        return self.snapshot({}), 'Carrito limpiado'

    def get_items(self, cart=None):
        cart = self.get_cart() if cart is None else cart
        if not cart:
            return [], 0.0, 0

        product_ids = {item.get('product_id') for item in cart.values()}
        product_ids.discard(None)
        products = {p.id: p for p in Product.query.filter(Product.id.in_(product_ids)).all()}
        sizes = {
            (s.product_id, s.size): s
            for s in ProductSize.query.filter(ProductSize.product_id.in_(product_ids)).all()
        }

        items = []
        total = 0.0
        item_count = 0

        for key, item in cart.items():
            product = products.get(item.get('product_id'))
            if not product:
                continue

            quantity = item.get('quantity', 0)
            unit_price = float(product.base_price or 0)
            if item.get('unit_price') != unit_price:
                item['unit_price'] = unit_price

            subtotal = quantity * unit_price
            total += subtotal
            item_count += quantity

            size_obj = sizes.get((product.id, item.get('size')))
            is_available = True
            unavailable_reason = None
            if not product.is_active:
                is_available = False
                unavailable_reason = 'Producto no disponible'
            elif not size_obj:
                is_available = False
                unavailable_reason = 'Talla no disponible'
            elif size_obj.available_quantity < quantity:
                is_available = False
                unavailable_reason = f'Stock insuficiente. Disponible: {size_obj.available_quantity}'

            product_data = product.to_dict()
            image_url = None
            if product_data['images']:
                image_url = url_for('public.product_image',
                                    image_id=product_data['images'][0]['id'])

            items.append({
                'key': key,
                'product': product_data,
                'size': item.get('size'),
                'color': item.get('color'),
                'quantity': quantity,
                'unit_price': unit_price,
                'subtotal': round(subtotal, 2),
                'is_available': is_available,
                'unavailable_reason': unavailable_reason,
                'available_quantity': size_obj.available_quantity if size_obj else 0,
                'image_url': image_url,
            })

        return items, round(total, 2), item_count

    def snapshot(self, cart=None):
        items, total, item_count = self.get_items(cart)
        return {'items': items, 'total': total, 'item_count': item_count}


cart_service = CartService()
