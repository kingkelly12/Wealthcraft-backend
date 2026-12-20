"""The profile's Owned grid (app/routes/profile_routes._owned_grid)."""
from app.routes import profile_routes


def test_the_same_business_bought_three_times_is_one_tile(fake_supabase):
    fake_supabase.rows('assets').extend([
        {'id': 'dog', 'name': 'Dog Walking Crew', 'category': 'business', 'image_url': 'dog.jpg'},
        {'id': 'cafe', 'name': 'Corner Cafe', 'category': 'business', 'image_url': 'cafe.jpg'},
    ])
    assets = [{'id': f'ua{i}', 'asset_id': 'dog', 'name': 'Dog Walking Crew', 'asset_type': 'business', 'value': 3000, 'quantity': 1}
              for i in range(3)] + [{'id': 'ua9', 'asset_id': 'cafe', 'name': 'Corner Cafe', 'asset_type': 'business', 'value': 5000, 'quantity': 1}]
    tiles = profile_routes._owned_grid(assets, [], [])
    assert [(t['name'], t['value'], t['image_url']) for t in tiles] == [('Dog Walking Crew ×3', 9000, 'dog.jpg'), ('Corner Cafe', 5000, 'cafe.jpg')]
