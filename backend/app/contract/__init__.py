"""Generated OpenAPI 0.2.2 models (`models.py`, datamodel-codegen; do not edit by hand).

The synthetic seed and the OpenAPI examples use the reserved `.test` top-level domain
(RFC 2606) so that no demo address can ever reach a real mailbox. `email-validator` rejects
special-use domains by default, which would make those synthetic accounts unable to log in,
so `.test` alone is accepted. Every other special-use name stays rejected.
"""

import email_validator as _email_validator

if "test" in _email_validator.SPECIAL_USE_DOMAIN_NAMES:
    _email_validator.SPECIAL_USE_DOMAIN_NAMES.remove("test")
