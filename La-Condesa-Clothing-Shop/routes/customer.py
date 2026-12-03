import mimetypes
import os

from flask import (Blueprint, request, redirect, url_for, render_template, flash,
                   jsonify, send_file, current_app, abort)
from flask_login import current_user, login_required

from extensions import db
from models import Order
from services.cart_service import CartError, cart_service
from services.order_service import order_service
from utils.decorators import customer_required
from utils.storage import open_receipt
from utils.upload import save_payment_receipt

customer_bp = Blueprint('customer', __name__)


def _wants_json():
    return request.is_json or request.accept_mimetypes.best == 'application/json'


def _payload():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form.to_dict()


@customer_bp.route('/dashboard')
@login_required
@customer_required
def dashboard():
    orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).limit(10).all()
    return render_template('customer/dashboard.html', orders=orders)


@customer_bp.route('/cart', methods=['GET', 'POST'])
@login_required
@customer_required
def cart():
    if request.method == 'POST':
        data = _payload()
        action = data.get('action')

        try:
            if action == 'add':
                snapshot, message, key = cart_service.add_item(
                    data.get('product_id'),
                    data.get('size'),
                    data.get('color'),
                    data.get('quantity', 1),
                )
                return jsonify({'success': message, 'message': message,
                                'cart': snapshot, 'cart_key': key})
            if action == 'update':
                snapshot, message = cart_service.update_item(
                    data.get('cart_key'), data.get('quantity', 1))
                return jsonify({'success': message, 'message': message, 'cart': snapshot})
            if action == 'remove':
                snapshot, message = cart_service.remove_item(data.get('cart_key'))
                return jsonify({'success': message, 'message': message, 'cart': snapshot})
            if action == 'clear':
                snapshot, message = cart_service.clear()
                return jsonify({'success': message, 'message': message, 'cart': snapshot})
        except CartError as error:
            return jsonify({'error': error.message}), error.status

        return jsonify({'error': 'Acción inválida'}), 400

    cart_items, total, item_count = cart_service.get_items()
    return render_template('customer/cart.html', cart_items=cart_items, total=total,
                           item_count=item_count)


@customer_bp.route('/checkout', methods=['GET', 'POST'])
@login_required
@customer_required
def checkout():
    cart = cart_service.get_cart()

    if not cart:
        flash('Tu carrito está vacío', 'warning')
        return redirect(url_for('customer.cart'))

    cart_items, total, _ = cart_service.get_items()
    unavailable_items = [item for item in cart_items if not item['is_available']]

    if unavailable_items:
        cart_service.remove_items([item['key'] for item in unavailable_items])
        flash(f'Se eliminaron {len(unavailable_items)} producto(s) no disponible(s)', 'warning')
        return redirect(url_for('customer.cart'))

    if request.method == 'POST':
        pickup_location = _payload().get('pickup_location')
        items = [
            {
                'product_id': item['product_id'],
                'size': item['size'],
                'color': item['color'],
                'quantity': item['quantity'],
                'unit_price': item['unit_price']
            }
            for item in cart.values()
        ]

        order, error = order_service.create_order(current_user.id, items, pickup_location)
        if error:
            if _wants_json():
                return jsonify({'error': str(error)}), 400
            flash(str(error), 'error')
            return redirect(url_for('customer.checkout'))

        if not order:
            flash('No se pudo crear el pedido', 'error')
            return redirect(url_for('customer.checkout'))

        cart_service.clear()
        flash('¡Pedido realizado exitosamente!', 'success')
        return redirect(url_for('customer.order_detail', order_id=order.id))

    return render_template('customer/checkout.html', cart_items=cart_items, total=total)


@customer_bp.route('/orders')
@login_required
@customer_required
def orders():
    user_orders = Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    return render_template('customer/orders.html', orders=user_orders)


@customer_bp.route('/orders/<int:order_id>')
@login_required
@customer_required
def order_detail(order_id):
    order = db.get_or_404(Order, order_id)

    if order.user_id != current_user.id:
        flash('Acceso denegado', 'error')
        return redirect(url_for('public.index'))

    return render_template('customer/order_detail.html', order=order)


@customer_bp.route('/orders/<int:order_id>/receipt')
@login_required
def payment_receipt(order_id):
    order = db.session.get(Order, order_id)
    if not order or not order.payment_receipt_path:
        abort(404)

    is_owner = order.user_id == current_user.id
    is_staff = current_user.role in ('employee', 'administrator', 'superuser')
    if not (is_owner or is_staff):
        abort(403)

    filename = os.path.basename(order.payment_receipt_path)
    try:
        stored = open_receipt(order.payment_receipt_path)
    except Exception:
        current_app.logger.exception('No se pudo acceder al comprobante del pedido %s', order_id)
        abort(404)

    if stored is None:
        abort(404)

    mimetype = mimetypes.guess_type(filename)[0] or 'application/octet-stream'
    return send_file(stored, mimetype=mimetype, download_name=filename)


@customer_bp.route('/orders/<int:order_id>/upload-receipt', methods=['POST'])
@login_required
@customer_required
def upload_receipt(order_id):
    order = db.get_or_404(Order, order_id)
    detail_url = url_for('customer.order_detail', order_id=order_id)

    if order.user_id != current_user.id:
        flash('Acceso denegado', 'error')
        return redirect(url_for('public.index'))

    if order.status == 'cancelled':
        flash('No se puede subir un comprobante de un pedido cancelado', 'error')
        return redirect(detail_url)

    if order.payment_status != 'pending':
        flash('El pago ya ha sido procesado', 'warning')
        return redirect(detail_url)

    file = request.files.get('receipt')
    if not file or not file.filename:
        flash('Debes seleccionar un archivo', 'error')
        return redirect(detail_url)

    receipt_path, error = save_payment_receipt(file, order_id)
    if error:
        flash(f'Error al subir comprobante: {error}', 'error')
        return redirect(detail_url)

    order, error = order_service.upload_receipt(order_id, receipt_path)
    if error:
        flash(f'Error: {error}', 'error')
    else:
        flash('Comprobante de pago subido exitosamente. Espera la confirmación.', 'success')

    return redirect(detail_url)
