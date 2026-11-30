from datetime import timedelta

import pytest
from flask import session

from extensions import db
from models import Product, ProductColor, ProductSize
from services.cart_service import CartError, cart_service
from utils.datetime_utils import utcnow


def make_product(name='Producto Carrito', stock=10, active=True, price=100):
    product = Product(name=name, description='Descripcion', base_price=price,
                      category_id=1, is_active=active)
    db.session.add(product)
    db.session.flush()
    db.session.add(ProductSize(product_id=product.id, size='M', stock_quantity=stock))
    db.session.add(ProductColor(product_id=product.id, color='Rojo'))
    db.session.commit()
    return product


def test_add_accumulates_and_returns_snapshot(app):
    product = make_product()
    with app.test_request_context('/'):
        snapshot, message, key = cart_service.add_item(product.id, 'M', 'Rojo', 2)
        assert message == 'Producto añadido al carrito'
        assert key == f'{product.id}_M_Rojo'
        assert snapshot['item_count'] == 2
        assert snapshot['total'] == 200.0

        snapshot, _, _ = cart_service.add_item(product.id, 'M', 'Rojo', 1)
        assert snapshot['item_count'] == 3
        assert snapshot['items'][0]['product']['name'] == 'Producto Carrito'


def test_add_validation_errors(app):
    product = make_product(stock=2)
    inactive = make_product(name='Inactivo', active=False)
    with app.test_request_context('/'):
        with pytest.raises(CartError) as error:
            cart_service.add_item('abc', 'M', 'Rojo', 1)
        assert error.value.message == 'Datos de producto inválidos'

        with pytest.raises(CartError) as error:
            cart_service.add_item(9999, 'M', 'Rojo', 1)
        assert error.value.status == 404

        with pytest.raises(CartError) as error:
            cart_service.add_item(inactive.id, 'M', 'Rojo', 1)
        assert error.value.message == 'Producto no disponible'

        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'M', 'Rojo', 'x')
        assert error.value.message == 'Cantidad inválida'

        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'M', 'Rojo', 0)
        assert error.value.message == 'La cantidad debe ser mayor a cero'

        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'M', 'Rojo', 11)
        assert 'máxima' in error.value.message

        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'XL', 'Rojo', 1)
        assert error.value.message == 'Talla no disponible'

        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'M', 'Azul', 1)
        assert error.value.message == 'Color no disponible'

        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'M', 'Rojo', 3)
        assert 'Stock insuficiente' in error.value.message


def test_add_rejects_accumulation_over_max(app):
    product = make_product(stock=20)
    with app.test_request_context('/'):
        cart_service.add_item(product.id, 'M', 'Rojo', 6)
        with pytest.raises(CartError) as error:
            cart_service.add_item(product.id, 'M', 'Rojo', 6)
        assert 'máxima' in error.value.message


def test_update_remove_clear(app):
    product = make_product(stock=5)
    with app.test_request_context('/'):
        cart_service.add_item(product.id, 'M', 'Rojo', 1)
        key = f'{product.id}_M_Rojo'

        snapshot, message = cart_service.update_item(key, 4)
        assert message == 'Carrito actualizado'
        assert snapshot['item_count'] == 4

        with pytest.raises(CartError) as error:
            cart_service.update_item(key, 6)
        assert 'Stock insuficiente' in error.value.message

        with pytest.raises(CartError) as error:
            cart_service.update_item('no-existe', 1)
        assert error.value.status == 404

        snapshot, message = cart_service.remove_item(key)
        assert message == 'Producto eliminado'
        assert snapshot['item_count'] == 0

        cart_service.add_item(product.id, 'M', 'Rojo', 2)
        snapshot, _ = cart_service.remove_items([key])
        assert snapshot['item_count'] == 0

        cart_service.add_item(product.id, 'M', 'Rojo', 1)
        snapshot, message = cart_service.clear()
        assert message == 'Carrito limpiado'
        assert snapshot['items'] == []


def test_cart_expiration_and_invalid_state(app):
    product = make_product()
    with app.test_request_context('/'):
        cart_service.add_item(product.id, 'M', 'Rojo', 1)
        session['cart_updated_at'] = (utcnow() - timedelta(minutes=120)).isoformat()
        assert cart_service.get_cart() == {}
        assert session['cart'] == {}

        session['cart_updated_at'] = 'fecha-invalida'
        assert cart_service.get_cart() == {}

        session.pop('cart_updated_at', None)
        session['cart'] = 'no-es-un-dict'
        assert cart_service.get_cart() == {}
        assert session['cart'] == {}


def test_snapshot_skips_missing_products_and_marks_unavailable(app):
    product = make_product(name='Se Agota', stock=1)
    with app.test_request_context('/'):
        session['cart'] = {
            f'{product.id}_M_Rojo': {
                'product_id': product.id, 'size': 'M', 'color': 'Rojo', 'quantity': 5,
            },
            '9999_M_Rojo': {
                'product_id': 9999, 'size': 'M', 'color': 'Rojo', 'quantity': 1,
            },
        }
        snapshot = cart_service.snapshot()
        assert snapshot['item_count'] == 5
        assert len(snapshot['items']) == 1
        assert snapshot['items'][0]['is_available'] is False
        assert 'Stock insuficiente' in snapshot['items'][0]['unavailable_reason']

        session['cart'][f'{product.id}_M_Rojo']['size'] = 'XL'
        snapshot = cart_service.snapshot()
        assert snapshot['items'][0]['unavailable_reason'] == 'Talla no disponible'

        product.is_active = False
        db.session.commit()
        snapshot = cart_service.snapshot()
        assert snapshot['items'][0]['unavailable_reason'] == 'Producto no disponible'
