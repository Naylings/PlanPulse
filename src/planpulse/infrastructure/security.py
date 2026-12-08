import hashlib
import hmac
import os

def hashPassword(plainPassword: str) -> str:
    """Mengubah password teks biasa menjadi format string salt$hash yang aman."""
    if not isinstance(plainPassword, str) or plainPassword.strip() == "":
        raise ValueError("Password harus berupa string dan tidak boleh kosong.")
    
    salt = os.urandom(16)
    passwordHash = hashlib.pbkdf2_hmac(
        "sha256",
        plainPassword.encode("utf-8"),
        salt,
        100000,
    )

    saltHex = salt.hex()
    hashHex = passwordHash.hex()

    return f"{saltHex}${hashHex}"

def verifyPassword(plainPassword: str, storedHash: str) -> bool:
    """Memverifikasi apakah plainPassword cocok dengan storedHash dari database."""
    if not isinstance(plainPassword, str) or not isinstance(storedHash, str):
        return False

    if plainPassword == "" or "$" not in storedHash:
        return False

    try:
        bagianHash = storedHash.split("$")
        if len(bagianHash) != 2:
            return False

        saltHex = bagianHash[0]
        originalHashHex = bagianHash[1]

        salt = bytes.fromhex(saltHex)
        originalHash = bytes.fromhex(originalHashHex)

        newHash = hashlib.pbkdf2_hmac(
            "sha256",
            plainPassword.encode("utf-8"),
            salt,
            100000,
        )
        return hmac.compare_digest(newHash, originalHash)
    except ValueError:
        return False