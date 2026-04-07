from django.urls import path
from .views import (
    VendorListCreate, VendorDetail, VendorByUser,
    VendorVerify, VendorSuspend, VendorActivate,
    VendorIncrementSales, VendorUpdateRating, VendorStats,
    VendorFollow, VendorUnfollow, VendorFollowers, VendorsFollowedByCustomer,
    VendorBankAccountList, BankAccountDelete, BankAccountSetPrimary
)

urlpatterns = [
    # Vendor CRUD
    path('vendors/', VendorListCreate.as_view(), name='vendor-list-create'),
    path('vendors/<int:pk>/', VendorDetail.as_view(), name='vendor-detail'),
    path('vendors/by-user/<int:user_id>/', VendorByUser.as_view(), name='vendor-by-user'),
    
    # Admin actions
    path('vendors/<int:pk>/verify/', VendorVerify.as_view(), name='vendor-verify'),
    path('vendors/<int:pk>/suspend/', VendorSuspend.as_view(), name='vendor-suspend'),
    path('vendors/<int:pk>/activate/', VendorActivate.as_view(), name='vendor-activate'),
    
    # Stats
    path('vendors/<int:pk>/increment-sales/', VendorIncrementSales.as_view(), name='vendor-increment-sales'),
    path('vendors/<int:pk>/update-rating/', VendorUpdateRating.as_view(), name='vendor-update-rating'),
    path('vendors/<int:pk>/stats/', VendorStats.as_view(), name='vendor-stats'),
    
    # Followers
    path('vendors/<int:pk>/follow/', VendorFollow.as_view(), name='vendor-follow'),
    path('vendors/<int:pk>/unfollow/', VendorUnfollow.as_view(), name='vendor-unfollow'),
    path('vendors/<int:pk>/followers/', VendorFollowers.as_view(), name='vendor-followers'),
    path('vendors/following/<int:customer_id>/', VendorsFollowedByCustomer.as_view(), name='vendors-following'),
    
    # Bank accounts
    path('vendors/<int:pk>/bank-accounts/', VendorBankAccountList.as_view(), name='vendor-bank-accounts'),
    path('bank-accounts/<int:pk>/', BankAccountDelete.as_view(), name='bank-account-delete'),
    path('bank-accounts/<int:pk>/set-primary/', BankAccountSetPrimary.as_view(), name='bank-account-set-primary'),
]
