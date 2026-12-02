from extensions import db
from utils.datetime_utils import utcnow

class Category(db.Model):
    """Product category model"""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    products = db.relationship('Product', backref='category', lazy='dynamic')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description
        }
    
    def __repr__(self):
        return f'<Category {self.name}>'

class Product(db.Model):
    """Product model with sizes, colors, and images"""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(1000), nullable=True)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=utcnow)
    
    # Relationships
    sizes = db.relationship('ProductSize', backref='product', lazy='dynamic', cascade='all, delete-orphan')
    colors = db.relationship('ProductColor', backref='product', lazy='dynamic', cascade='all, delete-orphan')
    images = db.relationship('ProductImage', backref='product', lazy='dynamic', cascade='all, delete-orphan')
    order_items = db.relationship('OrderItem', back_populates='product', lazy='dynamic')
    # Removed backref for movements to avoid conflict with InventoryMovement.product
    
    def get_total_stock(self):
        """Calculate total stock across all sizes"""
        return sum(size.stock_quantity for size in self.sizes)

    def get_available_stock(self):
        """Calculate stock available for sale (physical stock minus reservations)"""
        return sum(size.available_quantity for size in self.sizes)
    
    def to_dict(self, include_stock=True):
        result = {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'base_price': float(self.base_price) if self.base_price is not None else None,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'sizes': [s.to_dict() for s in self.sizes],
            'colors': [c.to_dict() for c in self.colors],
            'images': [i.to_dict() for i in self.images]
        }
        
        if include_stock:
            result['total_stock'] = self.get_total_stock()
        
        return result
    
    def __repr__(self):
        return f'<Product {self.name}>'

class ProductSize(db.Model):
    """Product size and stock tracking"""
    __tablename__ = 'product_sizes'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    size = db.Column(db.String(20), nullable=False)
    stock_quantity = db.Column(db.Integer, default=0, nullable=False)
    reserved_quantity = db.Column(db.Integer, default=0, nullable=False, server_default='0')

    __table_args__ = (
        db.UniqueConstraint('product_id', 'size', name='uq_product_size'),
    )

    @property
    def available_quantity(self):
        return max((self.stock_quantity or 0) - (self.reserved_quantity or 0), 0)
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'size': self.size,
            'stock_quantity': self.stock_quantity,
            'reserved_quantity': self.reserved_quantity,
            'available_quantity': self.available_quantity
        }
    
    def __repr__(self):
        return f'<ProductSize {self.product.name} - {self.size}>'

class ProductColor(db.Model):
    """Product color options"""
    __tablename__ = 'product_colors'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    color = db.Column(db.String(50), nullable=False)
    
    __table_args__ = (
        db.UniqueConstraint('product_id', 'color', name='uq_product_color'),
    )
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'color': self.color
        }
    
    def __repr__(self):
        return f'<ProductColor {self.product.name} - {self.color}>'

class ProductImage(db.Model):
    """Product image storage"""
    __tablename__ = 'product_images'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    image_path = db.Column(db.String(255), nullable=False)
    is_primary = db.Column(db.Boolean, default=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'product_id': self.product_id,
            'image_path': self.image_path,
            'is_primary': self.is_primary
        }
    
    def __repr__(self):
        return f'<ProductImage {self.product.name}>'

class ProductImageBlob(db.Model):
    """Binary image data persisted in the database (survives deploys)"""
    __tablename__ = 'product_image_blobs'

    image_id = db.Column(db.Integer,
                         db.ForeignKey('product_images.id', ondelete='CASCADE'),
                         primary_key=True)
    data = db.Column(db.LargeBinary, nullable=False)
    mime_type = db.Column(db.String(100), nullable=False, default='image/png')

    image = db.relationship('ProductImage', backref=db.backref(
        'blob', uselist=False, cascade='all, delete-orphan'))

    def __repr__(self):
        return f'<ProductImageBlob image_id={self.image_id}>'
