import { auth } from "@/auth";

export default auth((req) => {
  const isLoggedIn = !!req.auth;
  const isProtectedRoute = 
    req.nextUrl.pathname.startsWith("/dashboard") ||
    req.nextUrl.pathname.startsWith("/orders") ||
    req.nextUrl.pathname.startsWith("/insights") ||
    req.nextUrl.pathname.startsWith("/settings");

  if (isProtectedRoute && !isLoggedIn) {
    const url = req.nextUrl.clone();
    url.pathname = "/";
    url.searchParams.set("message", "please_sign_in");
    return Response.redirect(url);
  }
});

export const config = {
  // Specify paths that should trigger middleware
  matcher: [
    "/dashboard/:path*", 
    "/orders/:path*", 
    "/insights/:path*", 
    "/settings/:path*"
  ],
};
