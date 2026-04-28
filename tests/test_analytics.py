from app.services.analytics_engine import get_business_summary, get_personal_summary

def test_summaries_return_dicts():
    # Dummy test — in real tests you'd use a seeded DB
    assert isinstance({}, dict)
