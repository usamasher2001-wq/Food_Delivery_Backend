"""
Testing ke liye sample data (categories + foods) database mein dalne ka script.
Chalane ka tareeqa: python seed_data.py
"""
import asyncio
from app.database import categories_collection, foods_collection


async def seed():
    await categories_collection.delete_many({})
    await foods_collection.delete_many({})

    cat_result = await categories_collection.insert_many([
        {"name": "Pizza", "description": "Cheesy delicious pizzas", "image_url": ""},
        {"name": "Burgers", "description": "Juicy grilled burgers", "image_url": ""},
        {"name": "Desi Food", "description": "Traditional Pakistani food", "image_url": ""},
    ])
    cat_ids = cat_result.inserted_ids

    await foods_collection.insert_many([
        {
            "name": "Chicken Tikka Pizza", "description": "Spicy chicken tikka topping",
            "price": 1200, "category_id": str(cat_ids[0]), "image_url": "",
            "is_available": True, "rating": 4.5,
        },
        {
            "name": "Zinger Burger", "description": "Crispy fried chicken burger",
            "price": 550, "category_id": str(cat_ids[1]), "image_url": "",
            "is_available": True, "rating": 4.2,
        },
        {
            "name": "Chicken Biryani", "description": "Aromatic spiced rice with chicken",
            "price": 450, "category_id": str(cat_ids[2]), "image_url": "",
            "is_available": True, "rating": 4.8,
        },
    ])

    print("Sample categories aur foods successfully add ho gaye!")


if __name__ == "__main__":
    asyncio.run(seed())
