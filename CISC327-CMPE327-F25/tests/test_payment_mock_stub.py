import pytest
from unittest.mock import Mock, ANY
from services.library_service import pay_late_fees
from services.library_service import refund_late_fee_payment
from services.payment_service import PaymentGateway

# Test constants for clarity
VALID_PATRON_ID = "123456"
INVALID_PATRON_ID = "abc"

def test_pay_late_fees_successful_payment(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 1, 'title': 'Sample Book A'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 3, 'fee_amount': 1.50})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.process_payment.return_value = (True, "txn_123456", "Processed")
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 1, payment_gateway=payment_gateway_mock)
    assert is_success is True
    assert transaction_id == "txn_123456"
    assert "successful" in response_message
    payment_gateway_mock.process_payment.assert_called_once_with(patron_id=VALID_PATRON_ID, amount=1.50, description=ANY)

def test_pay_late_fees_payment_declined_gateway(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 2, 'title': 'Sample Book B'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 2, 'fee_amount': 1.00})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.process_payment.return_value = (False, None, "Card declined")
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 2, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert transaction_id is None
    assert "failed" in response_message
    payment_gateway_mock.process_payment.assert_called_once_with(patron_id=VALID_PATRON_ID, amount=1.00, description=ANY)

def test_pay_late_fees_invalid_patron_id(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 3, 'title': 'Sample Book C'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 1, 'fee_amount': 0.50})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    is_success, response_message, transaction_id = pay_late_fees(INVALID_PATRON_ID, 3, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert transaction_id is None
    assert "Invalid patron ID" in response_message
    payment_gateway_mock.process_payment.assert_not_called()

def test_pay_late_fees_zero_late_fees(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 4, 'title': 'Sample Book D'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 0, 'fee_amount': 0.00})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 4, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert transaction_id is None
    assert "No late fees" in response_message
    payment_gateway_mock.process_payment.assert_not_called()

def test_pay_late_fees_network_error_exception_handling(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 5, 'title': 'Sample Book E'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 4, 'fee_amount': 2.00})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.process_payment.side_effect = Exception("Network error")
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 5, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert transaction_id is None
    assert "processing error" in response_message
    payment_gateway_mock.process_payment.assert_called_once()

def test_pay_late_fees_no_fee_amount(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 5, 'title': 'Sample Book E'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 4})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 5, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert transaction_id is None
    assert "Unable to calculate" in response_message
    payment_gateway_mock.process_payment.assert_not_called()

def test_pay_late_fees_no_book(mocker):
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 4, 'fee_amount': 6.70})
    payment_gateway_mock = Mock(spec=PaymentGateway)
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 5, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert transaction_id is None
    assert "Book not found." in response_message
    payment_gateway_mock.process_payment.assert_not_called()

def test_pay_late_fees_no_pg(mocker):
    mocker.patch('services.library_service.get_book_by_id', return_value={'id': 5, 'title': 'Sample Book E'})
    mocker.patch('services.library_service.calculate_late_fee_for_book', return_value={'days_overdue': 4, 'fee_amount': 2.00})
    is_success, response_message, transaction_id = pay_late_fees(VALID_PATRON_ID, 5)
    assert is_success is True
    assert "successful" in response_message

def test_refund_late_fee_payment_successful_refund(mocker):
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.refund_payment.return_value = (True, "rf_123456")
    is_success, response_message = refund_late_fee_payment("txn_123456", 5.00, payment_gateway=payment_gateway_mock)
    assert is_success is True
    assert "rf_123456" in response_message
    payment_gateway_mock.refund_payment.assert_called_once()

def test_refund_late_fee_payment_invalid_transaction_id_rejection(mocker):
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.refund_payment.return_value = (True, "rf_123456")
    is_success, response_message = refund_late_fee_payment("taxid_123456", 5.00, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert "Invalid transaction ID" in response_message
    payment_gateway_mock.refund_payment.assert_not_called()

def test_refund_late_fee_payment_invalid_refund_amount_negative(mocker):
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.refund_payment.return_value = (True, "rf_123456")
    is_success, response_message = refund_late_fee_payment("txn_123456", -5.00, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert "greater than 0" in response_message
    payment_gateway_mock.refund_payment.assert_not_called()

def test_refund_late_fee_payment_invalid_refund_amount_zero(mocker):
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.refund_payment.return_value = (True, "rf_123456")
    is_success, response_message = refund_late_fee_payment("txn_123456", 0.00, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert "greater than 0" in response_message
    payment_gateway_mock.refund_payment.assert_not_called()

def test_refund_late_fee_payment_invalid_refund_amount_exceeds_15(mocker):
    payment_gateway_mock = Mock(spec=PaymentGateway)
    payment_gateway_mock.refund_payment.return_value = (True, "rf_123456")
    is_success, response_message = refund_late_fee_payment("txn_123456", 16.00, payment_gateway=payment_gateway_mock)
    assert is_success is False
    assert "exceeds maximum late fee" in response_message
    payment_gateway_mock.refund_payment.assert_not_called()

def test_refund_late_fee_payment_max_amount_success(mocker):
    pg = Mock(spec=PaymentGateway)
    pg.refund_payment.return_value = (True, "rf_max")
    ok, msg = refund_late_fee_payment("txn_999999", 15.00, payment_gateway=pg)
    assert ok is True
    assert "rf_max" in msg
    pg.refund_payment.assert_called_once_with("txn_999999", 15.00)

def test_refund_late_fee_payment_gateway_failure_format(mocker):
    pg = Mock(spec=PaymentGateway)
    pg.refund_payment.return_value = (False, "Insufficient funds")
    ok, msg = refund_late_fee_payment("txn_123456", 1.00, payment_gateway=pg)
    assert ok is False
    assert msg == "Refund failed: Insufficient funds"
    pg.refund_payment.assert_called_once_with("txn_123456", 1.00)

def test_refund_late_fee_payment_gateway_exception_includes_message(mocker):
    pg = Mock(spec=PaymentGateway)
    pg.refund_payment.side_effect = Exception("Downstream error")
    ok, msg = refund_late_fee_payment("txn_123456", 1.00, payment_gateway=pg)
    assert ok is False
    assert "Refund processing error: Downstream error" in msg
    pg.refund_payment.assert_called_once_with("txn_123456", 1.00)


def test_payment_gateway_verify_payment_status_invalid_txn(mocker):
    mocker.patch('services.payment_service.time.sleep')
    gateway = PaymentGateway()
    result = gateway.verify_payment_status("bad_id")
    assert result["status"] == "not_found"
    assert "Transaction not found" in result["message"]


def test_payment_gateway_verify_payment_status_valid_txn(mocker):
    mocker.patch('services.payment_service.time.sleep')
    gateway = PaymentGateway()
    result = gateway.verify_payment_status("txn_123456_999")
    assert result["transaction_id"] == "txn_123456_999"
    assert result["status"] == "completed"
    assert "amount" in result
    assert "timestamp" in result


def test_payment_gateway_process_payment_validation_failures(mocker):
    mocker.patch('services.payment_service.time.sleep')
    gateway = PaymentGateway()
    
    # Test amount <= 0
    success, txn, msg = gateway.process_payment("123456", 0.00, "desc")
    assert success is False
    assert txn == ""
    assert "Invalid amount" in msg
    
    # Test amount > 1000
    success, txn, msg = gateway.process_payment("123456", 2000.00, "desc")
    assert success is False
    assert txn == ""
    assert "exceeds limit" in msg
    
    # Test invalid patron ID length
    success, txn, msg = gateway.process_payment("12345", 50.00, "desc")
    assert success is False
    assert txn == ""
    assert "Invalid patron ID format" in msg


def test_payment_gateway_refund_payment_success_generates_refund_id(mocker):
    mocker.patch('services.payment_service.time.sleep')
    gateway = PaymentGateway()
    success, msg = gateway.refund_payment("txn_123456_abc", 7.50)
    assert success is True
    assert "Refund of $7.50 processed successfully" in msg
    assert "Refund ID: refund_txn_123456_abc_" in msg
