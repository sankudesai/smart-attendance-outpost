---
description: How to upload the project to GitHub
---

Follow these steps to upload your project to a new GitHub repository:

### 1. Initialize Git Repository
Run this command in your project terminal:
```bash
git init
```

### 2. Add Your Files
Stage all your files to be committed (except the ones listed in `.gitignore`):
```bash
git add .
```

### 3. Commit Your Changes
Create your first commit:
```bash
git commit -m "Initialize project with Outpost theme and Smart Attendance features"
```

### 4. Create a Repository on GitHub
1. Go to [GitHub](https://github.com) and log in.
2. Click the **+** icon in the top right and select **New repository**.
3. Name your repository (e.g., `smart-attendance-outpost`).
4. Keep it **Public** or **Private** as per your preference.
5. **Do not** initialize with a README, license, or gitignore (you already have them).
6. Click **Create repository**.

### 5. Connect Local Repository to GitHub
Run these commands to connect and push to your new repository:
```bash
git branch -M main
git remote add origin https://github.com/sankudesai/smart-attendance-outpost.git
git push -u origin main
```

### Troubleshooting: Push Rejected (Unrelated Histories)
If you see an error like `[rejected] main -> main (non-fast-forward)`, it means GitHub has files that you don't have locally.

**Option A: The Simple Way (Overwrite GitHub history)**
If you just created the repository and don't care about the initial README/License on GitHub, run this to force your local code up:
```bash
git push -u origin main --force
```

**Option B: The Safe Way (Merge GitHub files)**
If you want to keep the files already on GitHub:
```bash
git pull origin main --allow-unrelated-histories
git push -u origin main
```

### 6. Verify Upload
Refresh your GitHub repository page to see your files!
