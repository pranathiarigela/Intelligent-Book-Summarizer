# Test Cases – Intelligent Book Summarizer

This document describes all test cases executed for validating
functionality, security, and reliability of the Intelligent Book
Summarizer application.

Testing includes:
- Unit testing
- Integration testing
- Security testing
- User flow validation

## Test Environment

- OS: Windows 10
- Python: 3.10
- Frameworks: Flask, SQLAlchemy
- Testing Tool: Pytest
- Database: SQLite (test instance)
- Browser: Chrome (UI validation)

## Authentication Tests

| Test ID | Test Name | Input | Expected Result | Status |
|------|---------|------|----------------|--------|
| AUTH_01 | Register user | Valid username/email/password | User registered successfully | ✅ Pass |
| AUTH_02 | Login user | Valid credentials | Login successful | ✅ Pass |
| AUTH_03 | Login invalid | Wrong password | 401 Unauthorized | ✅ Pass |

## File Upload Tests

| Test ID | Test Name | Input | Expected Result | Status |
|------|---------|------|----------------|--------|
| UP_01 | Upload TXT file | Valid .txt file | File uploaded | ✅ Pass |
| UP_02 | Upload empty file | Empty file | Validation error | ✅ Pass |
| UP_03 | Upload large file | >10MB file | File size error | ✅ Pass |
| UP_04 | Upload invalid type | .exe file | Rejected | ✅ Pass |

## Summarization Tests

| Test ID | Test Name | Input | Expected Result | Status |
|------|---------|------|----------------|--------|
| SUM_01 | Generate summary | Uploaded book | Summary generated | ✅ Pass |
| SUM_02 | Bullet summary | Bullet option | Bullet points output | ✅ Pass |
| SUM_03 | Duplicate summary | Same settings | Reuse previous version | ✅ Pass |
| SUM_04 | Rate limit | >5 requests | 429 error | ✅ Pass |

## Export Tests

| Test ID | Test Name | Input | Expected Result | Status |
|------|---------|------|----------------|--------|
| EXP_01 | Export TXT | Valid summary | TXT downloaded | ✅ Pass |
| EXP_02 | Export PDF | Valid summary | PDF downloaded | ✅ Pass |
| EXP_03 | Unauthorized export | Not logged in | 401 error | ✅ Pass |

## Security Tests

| Test ID | Test Name | Input | Expected Result | Status |
|------|---------|------|----------------|--------|
| SEC_01 | Access without login | /books | 401 Unauthorized | ✅ Pass |
| SEC_02 | Rate limiting | Rapid requests | 429 Too Many Requests | ✅ Pass |
| SEC_03 | Admin-only route | Normal user | 403 Forbidden | ✅ Pass |

## Integration Test Flow

1. User registers
2. User logs in
3. User uploads a book
4. User generates summary
5. User exports summary

All steps executed successfully with correct state transitions.

## Bugs Identified and Resolved

| Bug | Description | Fix |
|----|------------|-----|
| Export test failed | Summary not created before export | Added summary setup in test |
| Rate limit test failed | Unauthorized access | Added login before test |
| Upload test failed | Text too short | Adjusted test data |

## Test Execution Result

All tests executed using:
pytest -v

Result:
6 passed, 0 failed

