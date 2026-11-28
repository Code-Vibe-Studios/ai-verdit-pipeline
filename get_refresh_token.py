"""Run ONCE on your own computer:  python get_refresh_token.py client_secret.json
Opens a browser, you sign in to the Google account that owns the channel, and it prints the refresh token to store as a GitHub secret."""
import sys
from google_auth_oauthlib.flow import InstalledAppFlow
flow = InstalledAppFlow.from_client_secrets_file(sys.argv[1], ["https://www.googleapis.com/auth/youtube.upload"])
c = flow.run_local_server(port=0, access_type="offline", prompt="consent")
print("\nYT_CLIENT_ID     =", c.client_id, "\nYT_CLIENT_SECRET =", c.client_secret, "\nYT_REFRESH_TOKEN =", c.refresh_token)
