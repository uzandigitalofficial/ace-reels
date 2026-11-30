# Set up YouTube Shorts (about 15 minutes, once)

1. Sign in to YouTube and create or pick the Stolen Valour brand channel (the channel the Shorts should go to).
2. Open console.cloud.google.com, create a project, then enable "YouTube Data API v3" under APIs and Services, Library.
3. Under OAuth consent screen: choose External, fill the app name and your email, and add your own Google account as a test user.
4. Under Credentials: Create credentials, OAuth client ID, type Desktop app. Download the JSON and save it as `C:\Users\muwai\ace-reels\client_secret.json` (it is git-ignored, never commit it).
5. In a terminal: `pip install google-auth-oauthlib`, then `cd C:\Users\muwai\ace-reels` and `python setup_youtube.py client_secret.json`. Sign in as the channel owner in the browser and tap Allow. It prints "Saved 3 secrets" when done.
6. Done. The next reel posts to YouTube automatically. Check the Actions log for "YouTube: uploaded".

Honest notes:
- Apps left in Testing mode get refresh tokens that expire after 7 days, so uploads would stop weekly. Publish the consent screen to production to avoid that. For the youtube.upload scope Google may then require app verification. Until verified, sign-in shows an "unverified app" warning (fine for your own account), and Google may lock videos uploaded through an unverified API project to private. If that happens, submit the YouTube API audit form (support.google.com/youtube/contact/yt_api_form).
- API quota is 10,000 units a day and one upload costs about 1,600, so the 3 reels a day fit but only just.
- YouTube Partner Program: roughly 500 subscribers plus 3 public uploads in 90 days and either 3,000 watch hours or 3 million Shorts views in 90 days for ad revenue (a lower tier gives fan funding). Do not expect income early.