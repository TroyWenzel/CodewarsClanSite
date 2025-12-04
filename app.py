from flask import Flask, jsonify, render_template
import requests
from bs4 import BeautifulSoup

app = Flask(__name__)

CODEWARS_API = "https://www.codewars.com/api/v1"


def get_user_avatar_and_github(username: str):
    """Scrape the Codewars profile page to get avatar and GitHub link."""
    try:
        url = f"https://www.codewars.com/users/{username}"
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=5)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find the avatar image
            avatar_img = soup.find('img', class_='avatar')
            avatar_url = None
            if avatar_img and avatar_img.get('src'):
                avatar_url = avatar_img['src']
                # Make sure it's a full URL
                if avatar_url.startswith('//'):
                    avatar_url = 'https:' + avatar_url
                elif avatar_url.startswith('/'):
                    avatar_url = 'https://www.codewars.com' + avatar_url
            
            # Find GitHub link - look in the profile stats/links section specifically
            github_url = None
            
            # Strategy 1: Look for links with GitHub icon or in a list of social links
            # These are typically in a section with class like 'profile-links', 'social-links', etc.
            social_sections = soup.find_all(['div', 'ul', 'section'], class_=lambda x: x and any(
                term in str(x).lower() for term in ['link', 'social', 'profile', 'account']
            ))
            
            for section in social_sections:
                links = section.find_all('a', href=True)
                for link in links:
                    href = link.get('href', '')
                    if 'github.com/' in href and 'github.com/codewars' not in href.lower():
                        # Clean up the URL
                        if not href.startswith('http'):
                            href = 'https://' + href.lstrip('/')
                        
                        # Extract username
                        parts = href.split('github.com/')
                        if len(parts) > 1 and parts[1]:
                            username_part = parts[1].split('/')[0].split('?')[0].split('#')[0].strip()
                            if username_part and username_part.lower() != 'codewars':
                                github_url = f"https://github.com/{username_part}"
                                print(f"Found GitHub profile for {username}: {github_url}")
                                break
                
                if github_url:
                    break
            
            # Strategy 2: If not found, look for any GitHub link that's NOT codewars
            if not github_url:
                all_links = soup.find_all('a', href=True)
                for link in all_links:
                    href = link.get('href', '')
                    if 'github.com/' in href and 'github.com/codewars' not in href.lower():
                        if not href.startswith('http'):
                            href = 'https://' + href.lstrip('/')
                        
                        parts = href.split('github.com/')
                        if len(parts) > 1 and parts[1]:
                            username_part = parts[1].split('/')[0].split('?')[0].split('#')[0].strip()
                            if username_part and username_part.lower() not in ['codewars', 'features', 'pricing', 'about', 'blog', 'explore', 'topics']:
                                github_url = f"https://github.com/{username_part}"
                                print(f"Found GitHub profile for {username}: {github_url}")
                                break
            
            return avatar_url, github_url
    except Exception as e:
        print(f"Error fetching profile for {username}: {e}")
    
    return None, None


def fetch_clan_members(clan_name: str):
    """Fetch members of a Codewars clan with avatars and GitHub links."""
    url = f"{CODEWARS_API}/clans/{clan_name}/members"
    resp = requests.get(url)

    if resp.status_code != 200:
        return None

    data = resp.json()
    members = data.get("data", [])
    detailed_members = []

    for m in members:
        username = m.get("username")
        
        # Get avatar and GitHub from profile page
        avatar_url, github_url = get_user_avatar_and_github(username)
        
        # Fallback to default if scraping failed
        if not avatar_url:
            avatar_url = "https://www.gravatar.com/avatar/00000000000000000000000000000000?d=mp&s=128"
        
        m["avatar"] = avatar_url
        m["github"] = github_url

        detailed_members.append(m)

    # Sort by honor descending
    detailed_members.sort(key=lambda m: m.get("honor", 0), reverse=True)

    return detailed_members


@app.route("/")
def home():
    clan_name = "AlgoLegion"
    members = fetch_clan_members(clan_name)

    if not members:
        return f"<h2>Clan '{clan_name}' not found.</h2>", 404

    return render_template("homepage.html", clan=clan_name, members=members)


@app.route("/leaderboard/<clan_name>")
def leaderboard_page(clan_name):
    members = fetch_clan_members(clan_name)

    if not members:
        return f"<h2>Clan '{clan_name}' not found.</h2>", 404

    return render_template("leaderboard.html", clan=clan_name, members=members)


@app.route("/api/clan/<clan_name>/leaderboard")
def api_clan_leaderboard(clan_name):
    members = fetch_clan_members(clan_name)
    return jsonify(members)


if __name__ == "__main__":
    app.run(debug=True)