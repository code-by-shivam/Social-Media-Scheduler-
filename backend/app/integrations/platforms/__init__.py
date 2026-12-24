from app.integrations.base import PlatformAdapter
from app.integrations.platforms.facebook import FacebookAdapter
from app.integrations.platforms.instagram import InstagramAdapter
from app.integrations.platforms.linkedin import LinkedInAdapter
from app.integrations.platforms.pinterest import PinterestAdapter
from app.integrations.platforms.twitter import TwitterAdapter
from app.modules.social_accounts.models import SocialPlatform

PLATFORM_ADAPTERS: dict[SocialPlatform, PlatformAdapter] = {
    SocialPlatform.LINKEDIN: LinkedInAdapter(),
    SocialPlatform.INSTAGRAM: InstagramAdapter(),
    SocialPlatform.FACEBOOK: FacebookAdapter(),
    SocialPlatform.TWITTER: TwitterAdapter(),
    SocialPlatform.PINTEREST: PinterestAdapter(),
}


def get_platform_adapter(platform: SocialPlatform) -> PlatformAdapter:
    """Return the registered PlatformAdapter for the given SocialPlatform."""
    return PLATFORM_ADAPTERS[platform]
