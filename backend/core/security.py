from passlib.context import CryptContext

# Configuring the hashing context
# Using pbkdf2_sha256 for high compatibility and security
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

def get_password_hash(password: str) -> str:
    """Computes a salted bcrypt hash for the provided password."""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against its salted hash counterpart."""
    return pwd_context.verify(plain_password, hashed_password)
