import NextAuth from "next-auth";
import Google from "next-auth/providers/google";

// Strictly validate that Google OAuth credentials are present on startup
if (!process.env.GOOGLE_CLIENT_ID || !process.env.GOOGLE_CLIENT_SECRET) {
  throw new Error("Missing GOOGLE_CLIENT_ID or GOOGLE_CLIENT_SECRET environment variables. Authentication cannot be initialized.");
}

export const { handlers, auth, signIn, signOut } = NextAuth({
  trustHost: true,
  providers: [
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET,
      authorization: {
        params: {
          access_type: "offline",
          response_type: "code",
          scope: "openid email profile", // Strictly no Gmail scopes
        },
      },
    }),
  ],
  secret: process.env.AUTH_SECRET,
  callbacks: {
    async signIn({ user, account, profile }) {
      if (account?.provider === "google") {
        const email = user.email;
        const name = user.name;
        const image_url = user.image;
        const google_id = profile?.sub || account.providerAccountId;

        if (!email) {
          console.error("No email returned from Google authentication");
          return false;
        }

        const supabaseUrl = process.env.SUPABASE_URL;
        const supabaseKey = process.env.SUPABASE_ANON_KEY;

        if (!supabaseUrl || !supabaseKey) {
          console.error("Supabase environment variables are missing; user sync skipped");
          return true; // Let sign-in proceed even if DB sync is not configured locally
        }

        const cleanUrl = supabaseUrl.replace(/\/$/, "");
        const syncUrl = `${cleanUrl}/rest/v1/users?on_conflict=email`;

        try {
          const syncResponse = await fetch(syncUrl, {
            method: "POST",
            headers: {
              "apikey": supabaseKey,
              "Authorization": `Bearer ${supabaseKey}`,
              "Content-Type": "application/json",
              "Prefer": "resolution=merge-duplicates" // Perform upsert on conflict
            },
            body: JSON.stringify({
              email,
              name,
              image_url,
              google_id,
              last_login: new Date().toISOString()
            })
          });

          if (!syncResponse.ok) {
            const errorText = await syncResponse.text();
            console.error("Failed to sync user to Supabase:", errorText);
          } else {
            console.log("Successfully synced user to Supabase:", email);
          }
        } catch (error) {
          console.error("Error during Supabase user sync:", error);
        }
      }
      return true;
    },
    async session({ session, token }) {
      if (session.user && token.sub) {
        session.user.id = token.sub;
      }
      return session;
    },
    async jwt({ token, user, account }) {
      if (account && user) {
        token.id = user.id;
      }
      return token;
    }
  },
  pages: {
    signIn: "/",
    error: "/",
  }
});
