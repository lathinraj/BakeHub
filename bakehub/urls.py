"""
URL configuration for bakehub project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from rest_framework.authtoken.views import obtain_auth_token
from django.conf import settings
from django.conf.urls.static import static
from api.views import *

urlpatterns = [
    path('admin/', admin.site.urls),
    path('register/',RegisterView.as_view()),
    path('token/',obtain_auth_token),
    path('profile/',ProfileView.as_view()),
    path('categories/',CategoryView.as_view()),
    path('products/',ProductView.as_view()),
    path('products/<int:pid>/',ProductDetailView.as_view()),
    path('cart/',CartView.as_view()),
    path('cart/<int:cid>/',CartDetailView.as_view()),
    path('orders/',OrderView.as_view()),
    path('orders/<int:oid>/',OrderDetailView.as_view()),
    path('cancelorder/<int:oid>/',CancelOrderView.as_view()),
    path('adminorders/',AdminOrderView.as_view()),
    path('adminorders/<int:oid>/',AdminOrderDetailView.as_view()),
    path('adminpayment/<int:oid>/',AdminPaymentView.as_view()),
    path('inventory/',AdminInventoryView.as_view()),
    path('inventory/<int:pid>/',AdminStockUpdateView.as_view()),
    path('lowstock/',LowStockView.as_view()),
    path('outofstock/',OutOfStockView.as_view()),
    path('admincustomers/',AdminCustomerView.as_view()),
    path('admincustomers/<int:cid>/',AdminCustomerDetailView.as_view()),
    path('admincustomerstatus/<int:cid>/',AdminStatusView.as_view()),
    path('admindashboard/',AdminDashBoard.as_view()),
    path('variants/',ProductVariantView.as_view()),
    path('variants/<int:vid>/',ProductVariantDetailView.as_view()),
    
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
