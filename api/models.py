from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):
    phone=models.CharField(max_length=15,unique=True)

class UserProfile(models.Model):
    user=models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    address=models.TextField(blank=True)
    city=models.CharField(max_length=100,blank=True)
    pincode=models.CharField(max_length=6,blank=True)
    def __str__(self):
        return self.user.username

class Category(models.Model):
    name=models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name

class Product(models.Model):
    category=models.ForeignKey(Category,on_delete=models.PROTECT)
    name=models.CharField(max_length=150)
    description=models.TextField(blank=True)
    price=models.DecimalField(max_digits=10, decimal_places=2)
    image=models.ImageField(upload_to="products/",blank=True)
    stock=models.PositiveIntegerField(default=0)
    is_available=models.BooleanField(default=True)

    def __str__(self):
        return self.name

class Cart(models.Model):
    user=models.ForeignKey(CustomUser,on_delete=models.CASCADE)
    product=models.ForeignKey(Product,on_delete=models.CASCADE)
    variant=models.ForeignKey('ProductVariant',on_delete=models.PROTECT,null=True,blank=True)
    quantity=models.PositiveIntegerField(default=1)

    class Meta:
        unique_together=('user','product','variant')

    def __str__(self):
        return self.product.name

class Order(models.Model):
    STATUS=[
        ('pending','Pending'),
        ('confirmed','Confirmed'),
        ('preparing','Preparing'),
        ('delivered','Delivered'),
        ('cancelled','Cancelled')
    ]
    
    PAYMENT_STATUS=[
            ('pending','Pending'),
            ('paid','Paid'),
            ('cancelled','Cancelled')
    ]
    user=models.ForeignKey(CustomUser,on_delete=models.PROTECT)
    total_amount=models.DecimalField(max_digits=10,decimal_places=2)
    address=models.TextField()
    status=models.CharField(max_length=20,choices=STATUS,default='pending')
    created_at=models.DateTimeField(auto_now_add=True)

    payment_method=models.CharField(max_length=20,default='COD')
    payment_status=models.CharField(max_length=20,choices=PAYMENT_STATUS,default='pending')

class OrderItem(models.Model):
    order=models.ForeignKey(Order,on_delete=models.CASCADE,related_name='items')
    product=models.ForeignKey(Product,on_delete=models.PROTECT)
    variant=models.ForeignKey('ProductVariant',on_delete=models.PROTECT,null=True,blank=True)
    variant_weight=models.CharField(max_length=20,blank=True,default='')
    quantity=models.PositiveIntegerField()
    price=models.DecimalField(max_digits=10,decimal_places=2)


class ProductVariant(models.Model):
    product=models.ForeignKey(Product,on_delete=models.CASCADE,related_name='variants')
    weight=models.CharField(max_length=20)
    price=models.DecimalField(max_digits=10,decimal_places=2)
    stock=models.PositiveIntegerField(default=0)

    class Meta:
        unique_together=('product','weight')

    def __str__(self):
        return f"{self.product.name}-{self.weight}"

