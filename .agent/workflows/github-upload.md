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
Run these commands to connect and push to your specific repository:
```bash
git branch -M main
git remote add origin https://github.com/sankudesai/finalyear.git
git push -u origin main
```

### 6. Verify Upload
Refresh your GitHub repository page to see your files!
