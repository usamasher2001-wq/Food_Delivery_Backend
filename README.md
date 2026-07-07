# Food Delivery App - Backend (FastAPI + MongoDB)

## Kya complete hua hai

**Phase 1 - Database Design** (`app/models.py`): Users, Categories, Foods, Cart, Orders,
Reviews, Coupons — sab collections ka structure define hai.

**Phase 2 - Backend APIs**:
- Auth: Register, Login, Logout, Forgot Password (+ Reset Password bonus)
- Food: Get Categories, Get Food List, Get Food Details
- Cart: Add to Cart, Remove from Cart, Update Quantity, Get Cart
- Order: Place Order, Get Orders, Cancel Order

---

## Setup karne ka tareeqa (Test karne se pehle)

### 1. MongoDB install/run karo
Agar aap ke paas local MongoDB nahi hai, sab se aasan tareeqa Docker hai:
```bash
docker run -d -p 27017:27017 --name mongo mongo:latest
```
Ya phir [MongoDB Atlas](https://www.mongodb.com/atlas) par free cloud database bana lo
aur us ka connection string `.env` mein daal do.

### 2. Python dependencies install karo
```bash
cd food_delivery_backend
pip install -r requirements.txt
```

### 3. `.env` file banao
`.env.example` ko copy kar ke `.env` bana lo:
```bash
cp .env.example .env
```
Agar local MongoDB use kar rahe ho to defaults hi kaafi hain.

### 4. Sample data dalo (testing ke liye)
```bash
python seed_data.py
```
Ye 3 categories aur 3 foods database mein dal dega.

### 5. Server chalao
```bash
uvicorn app.main:app --reload
```
Server yahan chalega: `http://127.0.0.1:8000`

---

## Test kaise karo

### Sab se aasan tareeqa: Swagger UI
Browser mein kholo: **http://127.0.0.1:8000/docs**

Yahan tumhe har API ka interactive form milega jahan se seedha "Try it out" kar ke
test kar sakte ho — bilkul Postman jaisa, koi extra tool download karne ki zaroorat nahi.

### Testing ka sahi order (sequence)

1. **Register** — `POST /api/auth/register`
   ```json
   {"name": "Ali Khan", "email": "ali@test.com", "password": "test1234", "phone": "03001234567"}
   ```

2. **Login** — `POST /api/auth/login`
   - Ye form-data leta hai (Swagger UI mein automatically form dikhega)
   - `username` field mein email daalo, `password` field mein password
   - Response mein `access_token` milega — ye copy kar lo

3. **Authorize karo** — Swagger UI ke top-right corner mein "Authorize" button hai,
   wahan token paste kar do (bina "Bearer " likhe, Swagger khud laga dega)

4. **Get Categories** — `GET /api/categories` (login zaroori nahi)

5. **Get Food List** — `GET /api/foods` (login zaroori nahi)

6. **Add to Cart** — `POST /api/cart/add` (login zaroori hai, Authorize karne ke baad)
   ```json
   {"food_id": "<foods list se koi id copy karo>", "quantity": 2}
   ```

7. **Get Cart** — `GET /api/cart`

8. **Place Order** — `POST /api/orders`
   ```json
   {"delivery_address": "House 123, Lahore"}
   ```

9. **Get Orders** — `GET /api/orders`

10. **Cancel Order** — `PUT /api/orders/{order_id}/cancel`

11. **Logout** — `POST /api/auth/logout`

12. **Forgot Password** — `POST /api/auth/forgot-password`
    ```json
    {"email": "ali@test.com"}
    ```
    Response mein `reset_token` milega (real app mein ye email pe jata hai,
    yahan testing ke liye seedha response mein de diya hai).

13. **Reset Password** — `POST /api/auth/reset-password`
    ```json
    {"token": "<upar wala reset_token>", "new_password": "newpass123"}
    ```

### curl se test karna (agar Swagger nahi use karna)
```bash
# Register
curl -X POST http://127.0.0.1:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{"name":"Ali Khan","email":"ali@test.com","password":"test1234"}'

# Login
curl -X POST http://127.0.0.1:8000/api/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=ali@test.com&password=test1234"

# Get Foods
curl http://127.0.0.1:8000/api/foods

# Add to Cart (TOKEN wahan wali jagah apna access_token daal do)
curl -X POST http://127.0.0.1:8000/api/cart/add \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"food_id":"FOOD_ID_HERE","quantity":2}'
```

---

## Project structure
```
food_delivery_backend/
├── app/
│   ├── main.py           # App entry point, sab routers yahan join hote hain
│   ├── config.py         # Settings (.env se)
│   ├── database.py       # MongoDB connection + collections
│   ├── models.py         # Phase 1: Sab collections ka schema
│   ├── routers/
│   │   ├── auth.py       # Register, Login, Logout, Forgot/Reset Password
│   │   ├── food.py       # Categories, Food List, Food Details
│   │   ├── cart.py       # Add/Remove/Update Cart
│   │   └── order.py      # Place/Get/Cancel Order
│   └── utils/
│       ├── security.py   # Password hashing + JWT
│       └── deps.py       # get_current_user (login check)
├── seed_data.py           # Sample test data daalne ka script
├── requirements.txt
└── .env.example
```

## Notes
- Reviews aur Coupons collections `models.py` mein design ho chuki hain (Phase 1 complete),
  lekin unke liye APIs abhi nahi banayi kyunke aap ne sirf Auth/Food/Cart/Order APIs maangi thi.
  Agar chahiye to bata dena, wo bhi bana dunga.
- Logout stateless JWT ke sath thoda tricky hota hai — maine ek "blacklist" collection banayi
  hai jo used token store karti hai taa ke wo dobara use na ho sake.
- Forgot Password mein asli email bhejne ke liye SMTP/SendGrid jaisi service chahiye hogi —
  abhi testing ke liye token seedha response mein wapas kar diya jata hai.
