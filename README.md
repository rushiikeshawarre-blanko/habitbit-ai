# HabitBite

HabitBite is a health intelligence tool that parses and audits food ordering history from Zomato and Swiggy (supporting files and copy-pasted text) to provide nutritionist-driven diet evaluations.

---

## 🥗 Health Intelligence Architecture

Unlike typical fitness trackers that display unreliable calorie and macro estimates (which cannot be verified from simple order emails), HabitBite utilizes a **Nutritionist-Driven Classification & Rules Engine**.

```
Data Layer (JSON/CSV/Text)
        ↓
Food Classification Engine (core/food_classification.json)
        ↓
Nutritionist Rules Engine (core/nutritionist_rules.json)
        ↓
Health Scores & Behavioral Metrics
        ↓
Explainability Breakdown (Positive & Negative Factors)
        ↓
AI Coach Interpretation (Interprets only, does not calculate)
```

---

## ⚙️ Scoring Methodology & Configuration

Scoring parameters and nutritionist rules are highly configurable and isolated from code or AI prompts.

### 1. Classification Tags
Each food item matches custom categories mapped in `backend/app/core/food_classification.json`:
* `healthy`: Clean, nutrient-dense whole foods (e.g. salad, oats).
* `high_protein`: High-protein items (e.g. paneer tikka, grilled chicken).
* `protein`: General clean protein entries (e.g. egg, dal, fish, chicken curry).
* `balanced`: Standard balanced carbs (e.g. biryani, dosa, roti, khichdi).
* `fast_food`: Commercially processed quick eats (e.g. burger, pizza, fries).
* `junk_food`: Heavily processed or deep fried choices (e.g. fried appetizers, donuts).
* `sugary_beverage`: Sugar-sweetened sodas and milkshakes.
* `dessert`: Sweets and treats.

### 2. Points Configuration
Nutritionist rules weights are stored in `backend/app/core/nutritionist_rules.json`:
* **Healthy:** `+8`
* **High Protein:** `+10`
* **Protein:** `+5`
* **Balanced:** `+5`
* **Fast Food:** `-6`
* **Junk Food:** `-8`
* **Dessert:** `-5`
* **Sugary Beverage:** `-4`

---

## 📈 Metric Ratios & Scores

* **Health Score (0-100):** A composite score derived from your Healthy Meal Ratio (+), Fast Food Ratio (-), Junk Food Ratio (-), and Dessert Frequency (-), along with average net rules engine points.
* **Protein Score (0-100):** Tracks the ratio of protein-rich selections in your order history.
* **Late Night Ordering %:** Audits the percentage of orders placed between 10 PM and 4 AM.
* **Weekend Binge Score (0-100):** Measures the drop in your diet quality index on weekends (Fri-Sun) compared to weekdays (Mon-Thu).

---

## 🤖 AI Coach Constraints
The AI Coach operates under a strict nutritionist context:
1. It is prohibited from fabricating gram weights (e.g. "you ate 80g of protein") or calorie numbers.
2. It cannot make medical diagnoses.
3. It serves strictly to explain the rules engine output.
4. Response is constrained to exactly 200 words across four markdown segments:
   * **1. Health Summary**
   * **2. Key Concern**
   * **3. Positive Habit**
   * **4. Improvement Suggestions**

---

## 🔐 Sprint 2: Google Authentication & Supabase Sync

This sprint implements secure authentication via Google OAuth (using Auth.js/NextAuth v5) and syncs user profiles to Supabase.

### 1. Google OAuth Setup
1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project or select an existing one.
3. Navigate to **APIs & Services > Credentials**.
4. Configure the **OAuth Consent Screen** (User type: External). Request the basic scopes: `openid`, `email`, and `profile` (strictly **no** Gmail API scopes).
5. Click **Create Credentials > OAuth client ID**.
6. Set the Application Type to **Web application**.
7. Under **Authorized redirect URIs**, add:
   ```
   http://localhost:3000/api/auth/callback/google
   ```
8. Save and retrieve your `Client ID` and `Client Secret`.

### 2. Supabase Users Database Setup
Run the following SQL in your Supabase SQL Editor to create the `users` table:
```sql
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  name TEXT,
  image_url TEXT,
  google_id TEXT,
  created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
  last_login TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);
```

### 3. Frontend Environment Configurations
Create a file named `frontend/.env.local` and add the following variables:
```env
# Google OAuth Credentials
GOOGLE_CLIENT_ID=your-google-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-google-client-secret

# NextAuth Settings
# Generate a secret using: openssl rand -hex 32
NEXTAUTH_SECRET=your-32-char-nextauth-secret
NEXTAUTH_URL=http://localhost:3000

# Supabase API Settings
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-supabase-anon-key
```
