from validators import check_date, check_whole_number

def test_check_date_valid():
    assert check_date("25-12-2025") is None

def test_check_date_notvalid():
    assert check_date("abc") is not None

def test_check_whole_number_valid():
    assert check_whole_number(5) is None

def test_check_whole_number_unvalid():
    assert check_whole_number(0) is not None

def test_check_whole_number_text():
    assert check_whole_number("5") is not None

def test_check_date_validformat():
    assert check_date("35-02-2026") is not None