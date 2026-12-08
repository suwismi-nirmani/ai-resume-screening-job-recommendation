import pytest
from fastapi import HTTPException

from app.extraction import MAX_FILE_SIZE, extract_resume_text


def error_status(filename, content):
    with pytest.raises(HTTPException) as error:
        extract_resume_text(filename, content)
    return error.value.status_code


def test_valid_txt_is_extracted():
    assert extract_resume_text("cv.txt", b"  Python developer  ") == "Python developer"


def test_unsupported_extension_rejected():
    assert error_status("cv.docx", b"hello") == 415


def test_empty_file_rejected():
    assert error_status("cv.txt", b"") == 400


def test_too_large_file_rejected():
    assert error_status("cv.txt", b"a" * (MAX_FILE_SIZE + 1)) == 413


def test_fake_pdf_rejected():
    assert error_status("cv.pdf", b"not really a pdf") == 400


def test_binary_txt_rejected():
    assert error_status("cv.txt", b"abc\x00\x01def") == 400


def test_non_utf8_txt_rejected():
    assert error_status("cv.txt", "café".encode("latin-1")) == 400


def test_whitespace_only_rejected():
    assert error_status("cv.txt", b"   \n\t ") == 422
