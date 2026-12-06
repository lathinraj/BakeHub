from rest_framework import serializers
from api.models import CustomUser,UserProfile,Category,Product,Cart,Order,OrderItem,ProductVariant
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from decimal import Decimal

class RegisterSerializer(serializers.ModelSerializer):
    password=serializers.CharField(write_only=True,validators=[validate_password])
    class Meta:
        model=CustomUser
        fields=['id','username','first_name','last_name','email','phone','password']

    @transaction.atomic
    def create(self,validated_data):
            user=CustomUser.objects.create_user(**validated_data)
            UserProfile.objects.create(user=user)
            return user
class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model=UserProfile
        fields=['id','address','city','pincode']
        read_only_fields=['id']

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model=Category
        fields='__all__'

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model=Product
        fields='__all__'
        extra_kwargs={
            'price':{'min_value':Decimal('0.00')},
            'stock':{'min_value':0}
        }

class CartSerializer(serializers.ModelSerializer):
    product_name=serializers.CharField(source='product.name',read_only=True)
    weight=serializers.CharField(source='variant.weight',read_only=True,default=None)
    total=serializers.SerializerMethodField()

    class Meta:
        model=Cart
        fields=['id','product','product_name','variant','weight','quantity','total']
        extra_kwargs={'quantity':{'min_value':1}}

    def get_total(self,obj):
        if obj.variant:
            return obj.variant.price * obj.quantity
        return obj.product.price * obj.quantity

class OrderItemSerializer(serializers.ModelSerializer):
    product_name=serializers.CharField(source='product.name',read_only=True)

    class Meta:
        model=OrderItem
        fields=['product','product_name','variant','variant_weight','quantity','price']
        read_only_fields=fields

class OrderSerializer(serializers.ModelSerializer):
    items=OrderItemSerializer(many=True,read_only=True)

    class Meta:
        model=Order
        fields=['id','total_amount','address','status','created_at','items','payment_method','payment_status']
        read_only_fields=['total_amount','status','created_at','payment_method','payment_status']

class InventorySerializer(serializers.ModelSerializer):
    stock_status=serializers.SerializerMethodField()

    class Meta:
        model=Product
        fields=['id','name','stock','is_available','stock_status']
        read_only_fields=['id','name']
        extra_kwargs={'stock':{'min_value':0}}

    def get_stock_status(self,obj):
        if obj.stock==0:
            return "Out of Stock"
        elif obj.stock<=5:
            return "Low Stock"
        return "In Stock"

class AdminCustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model=CustomUser
        fields=[
            'id','username','first_name','last_name','email','phone','is_active','date_joined'
        ]
        read_only_fields=fields

class AdminOrderSerializer(OrderSerializer):
    username=serializers.CharField(source='user.username',read_only=True)

    class Meta(OrderSerializer.Meta):
        fields=OrderSerializer.Meta.fields+['username']

class ProductVariantSerializer(serializers.ModelSerializer):
    product_name=serializers.CharField(source='product.name',read_only=True)

    class Meta:
        model=ProductVariant
        fields=['id','product','product_name','weight','price','stock']
        extra_kwargs={
            'price':{'min_value':Decimal('0.01')},
            'stock':{'min_value':0}
        }

class VariantInventorySerializer(serializers.ModelSerializer):
    product_name=serializers.CharField(source='product.name',read_only=True)
    stock_status=serializers.SerializerMethodField()

    class Meta:
        model=ProductVariant
        fields=['id','product','product_name','weight','stock','stock_status']

    def get_stock_status(self,obj):
        if obj.stock==0:
            return "Out of Stock"
        elif obj.stock<=5:
            return "Low Stock"
        return "In Stock"