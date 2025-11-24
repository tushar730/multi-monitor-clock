# Setting Up GitHub Repository

## Option 1: Manual Setup (Recommended - Fastest)

### Step 1: Create Repository on GitHub
1. Go to https://github.com/new
2. **Repository name**: `multi-monitor-dancing-cat-clock`
3. **Description**: `A beautiful multi-monitor digital clock with dancing cat, audio equalizer, and smooth animations`
4. Choose **Public** or **Private**
5. **DO NOT** check "Add a README file" (we already have one)
6. **DO NOT** add .gitignore or license (we already have them)
7. Click **"Create repository"**

### Step 2: Connect and Push
After creating the repository, GitHub will show you commands. Use these:

```bash
cd /home/tsr/Desktop/clock
git remote add origin https://github.com/YOUR_USERNAME/multi-monitor-dancing-cat-clock.git
git branch -M main
git push -u origin main
```

Replace `YOUR_USERNAME` with your actual GitHub username.

---

## Option 2: Using GitHub CLI (If you want to install it)

### Install GitHub CLI
```bash
# For Ubuntu/Debian
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo dd of=/usr/share/keyrings/githubcli-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/githubcli-archive-keyring.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/github-cli.list > /dev/null
sudo apt update
sudo apt install gh

# Authenticate
gh auth login
```

### Create Repository with CLI
```bash
cd /home/tsr/Desktop/clock
gh repo create multi-monitor-dancing-cat-clock --public --description "A beautiful multi-monitor digital clock with dancing cat, audio equalizer, and smooth animations" --source=. --remote=origin --push
```

---

## After Setup

Your repository will be available at:
`https://github.com/YOUR_USERNAME/multi-monitor-dancing-cat-clock`

### Future Updates
To push future changes:
```bash
git add .
git commit -m "Your commit message"
git push
```

