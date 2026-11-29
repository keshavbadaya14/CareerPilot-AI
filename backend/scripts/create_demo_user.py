from getpass import getpass

from sqlalchemy import select

from pwdlib import PasswordHash

from app.db.session import SessionLocal

from app.models.user import User


password_hasher = PasswordHash.recommended()


def create_demo_user():

    email = "demo@example.com"

    with SessionLocal.begin() as db:

        existing_user = db.scalar(
            select(User)
            .where(User.email == email)
        )

        if existing_user:

            print(
                "Demo user already exists:",
                existing_user.id
            )

            return

        password = getpass(
            "Enter a development password: "
        )

        if len(password) < 12:

            raise ValueError(
                "Use at least 12 characters"
            )

        user = User(
            full_name="Demo User",

            email=email,

            password_hash=(
                password_hasher.hash(password)
            )
        )

        db.add(user)

        db.flush()

        print(
            "Created demo user with ID:",
            user.id
        )


if __name__ == "__main__":

    create_demo_user()