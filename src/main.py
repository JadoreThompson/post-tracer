import asyncio

from auth.service.auth import AuthService


async def main():
    service = AuthService()
    access_token = await service.get_access_token()
    print(f"Access Token: {access_token}")


if __name__ == "__main__":
    asyncio.run(main())