from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from api.serializers import RegisterSerializer,ProfileSerializer,CategorySerializer,ProductSerializer,CartSerializer,OrderSerializer,InventorySerializer,AdminCustomerSerializer,AdminOrderSerializer,ProductVariantSerializer,VariantInventorySerializer
from api.models import UserProfile,Category,Product,Cart,Order,OrderItem,CustomUser,ProductVariant
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Sum,ProtectedError


# Create your views here.c
class RegisterView(APIView):
    permission_classes=[AllowAny]
    def post(self,request):
        serializer=RegisterSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data,status=status.HTTP_201_CREATED)
        return Response(serializer.errors,status=status.HTTP_400_BAD_REQUEST)

class ProfileView(APIView):
    permission_classes=[IsAuthenticated]

    def get(self, request):
        profile=get_object_or_404(UserProfile,user=request.user)
        serializer=ProfileSerializer(profile)
        return Response(serializer.data)

    def put(self, request):
        profile=get_object_or_404(UserProfile,user=request.user)
        serializer=ProfileSerializer(profile, data=request.data)

        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)

        return Response(serializer.errors, status=400)

class CategoryView(APIView):

    def get_permissions(self):
        if self.request.method=="POST":
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self,request):
        categories=Category.objects.all().order_by('id')
        serializer=CategorySerializer(categories,many=True)
        return Response(serializer.data)

    def post(self,request):
        serializer=CategorySerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data,status=201)
        return Response(serializer.errors, status=400)

class ProductView(APIView):

    def get_permissions(self):
        if self.request.method=="POST":
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self,request):
        products=Product.objects.all()
        serializer=ProductSerializer(products,many=True)
        return Response(serializer.data)

    def post(self, request):
        serializer=ProductSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data,status=201)

class ProductDetailView(APIView):

    def get_permissions(self):
        if self.request.method in ["PUT","DELETE"]:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self, request, pid):
        product=get_object_or_404(Product,id=pid)
        serializer=ProductSerializer(product)
        return Response(serializer.data)

    @transaction.atomic
    def put(self,request,pid):
        product=get_object_or_404(
            Product.objects.select_for_update(),id=pid
        )

        serializer=ProductSerializer(product,data=request.data)
        serializer.is_valid(raise_exception=True)

        stock=serializer.validated_data.get('stock',product.stock)

        if product.variants.exists() and stock!=product.stock:
            return Response({"error":"Update variant stock instead"},status=400)

        serializer.save()
        return Response(serializer.data)
    
    def delete(self, request,pid):
        product=get_object_or_404(Product,id=pid)
        try:
            product.delete()
        except ProtectedError:
            return Response({"error":"Product is in use"},status=400)
        return Response(status=204)

class CartView(APIView):
    permission_classes=[IsAuthenticated]

    def get(self,request):
        cart=Cart.objects.filter(user=request.user)
        serializer=CartSerializer(cart,many=True)

        grand_total=sum(
            (i.variant.price if i.variant else i.product.price)*i.quantity
            for i in cart
        )
        return Response({"items":serializer.data,"grand_total":grand_total})
    @transaction.atomic
    def post(self,request):
        serializer=CartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        product=serializer.validated_data['product']
        variant=serializer.validated_data.get('variant')
        quantity=serializer.validated_data.get('quantity',1)

        product=Product.objects.select_for_update().get(id=product.id)

        if variant:
            variant=get_object_or_404(ProductVariant.objects.select_for_update(),id=variant.id)
            
        if variant and variant.product_id!=product.id:
            return Response({"error":"Invalid variant"},status=400)

        if not variant and product.variants.exists():
            return Response({"error":"Select a variant"},status=400)

        stock=variant.stock if variant else product.stock

        if not product.is_available or quantity > stock:
            return Response({"error": "Insufficient stock"}, status=400)

        if Cart.objects.filter(user=request.user,product=product,variant=variant).exists():
            return Response({"error":"Product already in cart"},status=400)
        
        serializer.save(user=request.user)
        return Response(serializer.data,status=201)

class CartDetailView(APIView):
    permission_classes=[IsAuthenticated]

    def put(self,request,cid):
        cart=get_object_or_404(Cart,id=cid,user=request.user)

        if 'product' in request.data or 'variant' in request.data:
            return Response({"error":"Cannot change product or variant"},status=400) 


        serializer=CartSerializer(cart,data=request.data,partial=True)
        serializer.is_valid(raise_exception=True)

        quantity=serializer.validated_data.get('quantity',cart.quantity)
        stock=cart.variant.stock if cart.variant else cart.product.stock

        if not cart.product.is_available or quantity > stock:
            return Response({"error":"Insufficient stock"},status=400)

        serializer.save()
        return Response(serializer.data)

    def delete(self,request,cid):
        cart=get_object_or_404(Cart,id=cid,user=request.user)
        cart.delete()
        return Response(status=204)

class OrderView(APIView):
    permission_classes=[IsAuthenticated]

    def get(self,request):
        orders=Order.objects.filter(user=request.user)
        serializer=OrderSerializer(orders,many=True)
        return Response(serializer.data)

    @transaction.atomic
    def post(self,request):
        serializer=OrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        cart=list(Cart.objects.select_for_update().filter(user=request.user))

        if  not cart:
            return Response({"error":"Cart is empty"},status=400)

        total=0
        items=[]
        seen=set()

        for i in cart:
            product=Product.objects.select_for_update().get(id=i.product_id)
            variant=None

            if i.variant_id:
                variant=ProductVariant.objects.select_for_update().get(id=i.variant_id)

                if variant.product_id!=product.id:
                   return Response({"error":"Invalid variant"},status=400)
            elif product.variants.exists():
                return Response({"error":"Select a variant"},status=400)

            stock_item=variant if variant else product

            key=(i.product_id,i.variant_id)

            if key in seen:
                return Response({"error":"Duplicate cart item"},status=400)

            seen.add(key)
            

            if not product.is_available or i.quantity > stock_item.stock:
                return Response({"error":"Insufficient stock"},status=400)

            total+=stock_item.price*i.quantity
            items.append((i,product,variant,stock_item))

        order=serializer.save(user=request.user,total_amount=total)

        for i,product,variant,stock_item in items:
            OrderItem.objects.create(
                order=order,
                product=product,
                variant=variant,
                variant_weight=variant.weight if variant else '',
                quantity=i.quantity,
                price=stock_item.price
            )

            stock_item.stock-=i.quantity
            stock_item.save(update_fields=['stock'])

        Cart.objects.filter(id__in=[i.id for i in cart]).delete()

        return Response(OrderSerializer(order).data,status=201)

class OrderDetailView(APIView):
    permission_classes=[IsAuthenticated]

    def get(self,request,oid):
        order=get_object_or_404(Order,id=oid,user=request.user)
        serializer=OrderSerializer(order)
        return Response(serializer.data)

class CancelOrderView(APIView):
    permission_classes=[IsAuthenticated]

    @transaction.atomic
    def post(self,request,oid):
        order=get_object_or_404(
            Order.objects.select_for_update(),
            id=oid,user=request.user
        )

        if order.status!='pending':
            return Response({"error":"Cannot Cancel this order"},status=400)

        for i in order.items.all():
            if i.variant_id:
                stock_item=ProductVariant.objects.select_for_update().get(id=i.variant_id)
            else:
                stock_item=Product.objects.select_for_update().get(id=i.product_id)

            stock_item.stock+=i.quantity
            stock_item.save(update_fields=['stock'])

        order.status='cancelled'
        order.payment_status='cancelled'
        order.save()

        return Response(OrderSerializer(order).data)

class AdminOrderView(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request):
        orders=Order.objects.all()
        serializer=AdminOrderSerializer(orders,many=True)
        return Response(serializer.data)

class AdminOrderDetailView(APIView):
    permission_classes=[IsAdminUser]

    @transaction.atomic
    def patch(self,request,oid):
        order=get_object_or_404(
            Order.objects.select_for_update(),id=oid
        )

        next_status={
            'pending':'confirmed',
            'confirmed':'preparing',
            'preparing':'delivered'
        }

        new_status=request.data.get('status')

        if not new_status or next_status.get(order.status)!=new_status:
            return Response({"error":"Invalid status change"},status=400)

        order.status=new_status
        order.save()

        return Response(OrderSerializer(order).data)

class AdminPaymentView(APIView):
    permission_classes=[IsAdminUser]

    @transaction.atomic
    def patch(self,request,oid):
        order=get_object_or_404(
            Order.objects.select_for_update(),id=oid
        )

        if order.status!='delivered':
            return Response({"error":"Order is not delivered"},status=400)

        if order.payment_status!='pending':
            return Response({"error":"Invalid Payment status"},status=400)

        order.payment_status='paid'
        order.save()

        return Response(OrderSerializer(order).data)

class AdminInventoryView(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request):
        products=Product.objects.filter(variants__isnull=True)
        variants=ProductVariant.objects.all()

        return Response({
            "products":InventorySerializer(products,many=True).data,
            "variants":VariantInventorySerializer(variants,many=True).data
        })

class AdminStockUpdateView(APIView):
    permission_classes=[IsAdminUser]

    @transaction.atomic
    def patch(self,request,pid):
        product=get_object_or_404(
            Product.objects.select_for_update(),id=pid
        )
        if 'stock' in request.data and product.variants.exists():
            return Response({"error":"Update variant stock instead"},status=400)

        serializer=InventorySerializer(
            product,data=request.data,partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

class LowStockView(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request):
        products=Product.objects.filter(variants__isnull=True,stock__gt=0,stock__lte=5)
        variants=ProductVariant.objects.filter(stock__gt=0,stock__lte=5)
        return Response({
            "products":InventorySerializer(products,many=True).data,
            "variants":VariantInventorySerializer(variants,many=True).data
        })

class OutOfStockView(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request):
        products=Product.objects.filter(variants__isnull=True,stock=0)
        variants=ProductVariant.objects.filter(stock=0)
        return Response({
            "products":InventorySerializer(products,many=True).data,
            "variants":VariantInventorySerializer(variants,many=True).data
        })

class AdminCustomerView(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request):
        customers=CustomUser.objects.filter(is_staff=False,is_superuser=False)
        serializer=AdminCustomerSerializer(customers,many=True)
        return Response(serializer.data)

class AdminCustomerDetailView(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request,cid):
        customer=get_object_or_404(CustomUser,id=cid,is_staff=False,is_superuser=False)
        serializer=AdminCustomerSerializer(customer)
        return Response(serializer.data)

class AdminStatusView(APIView):
    permission_classes=[IsAdminUser]

    def patch(self,request,cid):
        customer=get_object_or_404(CustomUser,id=cid,is_staff=False,is_superuser=False)
        is_active=request.data.get('is_active')

        if not isinstance(is_active,bool):
            return Response({"error":"Invalid Status"},status=400)
        customer.is_active=is_active
        customer.save(update_fields=['is_active'])
        return Response(AdminCustomerSerializer(customer).data)

class AdminDashBoard(APIView):
    permission_classes=[IsAdminUser]

    def get(self,request):
        products=Product.objects.filter(variants__isnull=True)
        variants=ProductVariant.objects.all()

        data={
            "total_customers":CustomUser.objects.filter(is_staff=False,is_superuser=False).count(),
            "total_products":Product.objects.count(),
            "total_variants":variants.count(),
            "total_orders":Order.objects.count(),
            "pending_orders":Order.objects.filter(status='pending').count(),
            "delivered_orders":Order.objects.filter(status='delivered').count(),
            "cancelled_orders":Order.objects.filter(status='cancelled').count(),

            "low_stock":products.filter(stock__gt=0,stock__lte=5).count()+
                        variants.filter(stock__gt=0,stock__lte=5).count(),

            "out_of_stock":products.filter(stock=0).count()+
                           variants.filter(stock=0).count(),

            "total_revenue":Order.objects.filter(
                status='delivered',payment_status='paid'
            ).aggregate(total=Sum('total_amount'))['total'] or 0
        }

        return Response(data)

class ProductVariantView(APIView):
    def get_permissions(self):
        if self.request.method=="POST":
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get(self,request):
        variants=ProductVariant.objects.all()
        serializer=ProductVariantSerializer(variants,many=True)
        return Response(serializer.data)

    def post(self,request):
        serializer=ProductVariantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data,status=201)

class ProductVariantDetailView(APIView):
    def get_permissions(self):
        if self.request.method in ["PATCH","DELETE"]:
            return[IsAdminUser()]
        return[IsAuthenticated()]

    def get(self,request,vid):
        variant=get_object_or_404(ProductVariant, id=vid)
        serializer=ProductVariantSerializer(variant)
        return Response(serializer.data)
    @transaction.atomic
    def patch(self,request,vid):
        variant=get_object_or_404(ProductVariant.objects.select_for_update(),id=vid)

        if 'product' in request.data:
            return Response({"error":"Cannot change product"},status=400)


        serializer=ProductVariantSerializer(variant,data=request.data,partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)
    
    def delete(self,request,vid):
        variant=get_object_or_404(ProductVariant,id=vid)

        try:
            variant.delete()
        except ProtectedError:
            return Response({"error":"Variant is in use"},status=400)
        return Response(status=204)