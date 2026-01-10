"use client";

import { useAuth } from "@clerk/nextjs";
import { useEffect, useState } from "react";

export default function AuthTestPage() {
  const { getToken, isLoaded, userId } = useAuth();
  const [testResult, setTestResult] = useState<any>(null);
  const [adminTestResult, setAdminTestResult] = useState<any>(null);
  const [debugResult, setDebugResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const testAuth = async () => {
    if (!isLoaded || !userId) {
      setError("Please sign in first");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const token = await getToken();
      const apiUrl =
        process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

      const response = await fetch(`${apiUrl}/auth/test`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${await response.text()}`);
      }

      const data = await response.json();
      setTestResult(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const testAdminAuth = async () => {
    if (!isLoaded || !userId) {
      setError("Please sign in first");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const token = await getToken();
      const apiUrl =
        process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

      const response = await fetch(`${apiUrl}/auth/admin-test`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`HTTP ${response.status}: ${errorText}`);
      }

      const data = await response.json();
      setAdminTestResult(data);
    } catch (err: any) {
      setError(err.message);
      setAdminTestResult({ error: err.message });
    } finally {
      setLoading(false);
    }
  };

  const debugJWT = async () => {
    if (!isLoaded || !userId) {
      setError("Please sign in first");
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const token = await getToken();
      const apiUrl =
        process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

      const response = await fetch(`${apiUrl}/auth/debug`, {
        headers: {
          Authorization: `Bearer ${token}`,
        },
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${await response.text()}`);
      }

      const data = await response.json();
      setDebugResult(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  if (!isLoaded) {
    return <div className="p-8">Loading...</div>;
  }

  if (!userId) {
    return (
      <div className="p-8">
        <h1 className="text-2xl font-bold mb-4">Authentication Test</h1>
        <p className="text-red-600">Please sign in to test authentication</p>
        <a href="/sign-in" className="text-blue-600 underline mt-4 block">
          Go to Sign In
        </a>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <h1 className="text-3xl font-bold mb-6">Phase 1: Authentication Test</h1>

      <div className="space-y-4 mb-8">
        <div className="bg-gray-50 border border-gray-300 rounded p-4">
          <h2 className="font-semibold text-lg mb-2">🔍 Debug JWT Token</h2>
          <p className="text-sm text-gray-600 mb-4">
            See what's inside your Clerk JWT token (useful for troubleshooting)
          </p>
          <button
            onClick={debugJWT}
            disabled={loading}
            className="bg-gray-600 text-white px-4 py-2 rounded hover:bg-gray-700 disabled:opacity-50"
          >
            {loading ? "Loading..." : "Debug JWT"}
          </button>
        </div>

        <div className="bg-blue-50 border border-blue-200 rounded p-4">
          <h2 className="font-semibold text-lg mb-2">
            User Authentication Test
          </h2>
          <p className="text-sm text-gray-600 mb-4">
            Tests if Clerk JWT verification is working and user record is
            created
          </p>
          <button
            onClick={testAuth}
            disabled={loading}
            className="bg-blue-600 text-white px-4 py-2 rounded hover:bg-blue-700 disabled:opacity-50"
          >
            {loading ? "Testing..." : "Test User Auth"}
          </button>
        </div>

        <div className="bg-purple-50 border border-purple-200 rounded p-4">
          <h2 className="font-semibold text-lg mb-2">
            Admin Authentication Test
          </h2>
          <p className="text-sm text-gray-600 mb-4">
            Tests if admin role checking works (only for admin emails)
          </p>
          <button
            onClick={testAdminAuth}
            disabled={loading}
            className="bg-purple-600 text-white px-4 py-2 rounded hover:bg-purple-700 disabled:opacity-50"
          >
            {loading ? "Testing..." : "Test Admin Auth"}
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded p-4 mb-4">
          <h3 className="font-semibold text-red-800">Error</h3>
          <p className="text-red-600 text-sm">{error}</p>
        </div>
      )}

      {debugResult && (
        <div className="bg-gray-50 border border-gray-300 rounded p-4 mb-4">
          <h3 className="font-semibold text-gray-800 mb-2">
            JWT Token Contents 🔍
          </h3>
          <div className="text-sm mb-2">
            <strong>Email in token:</strong>{" "}
            {debugResult.extracted_user_data.email || (
              <span className="text-orange-600">
                ⚠️ No email found - Configure Clerk JWT template!
              </span>
            )}
          </div>
          <details className="mt-2">
            <summary className="cursor-pointer text-blue-600 hover:text-blue-800">
              View full token contents
            </summary>
            <pre className="text-xs bg-white p-3 rounded overflow-auto mt-2">
              {JSON.stringify(debugResult, null, 2)}
            </pre>
          </details>
          {!debugResult.extracted_user_data.email && (
            <div className="mt-3 bg-orange-50 border border-orange-200 rounded p-3">
              <p className="text-sm text-orange-800 font-semibold">
                📝 Action Required:
              </p>
              <p className="text-sm text-orange-700 mt-1">
                See{" "}
                <code className="bg-orange-100 px-1 rounded">
                  CLERK_SETUP_GUIDE.md
                </code>{" "}
                to configure Clerk JWT template to include email
              </p>
            </div>
          )}
        </div>
      )}

      {testResult && (
        <div className="bg-green-50 border border-green-200 rounded p-4 mb-4">
          <h3 className="font-semibold text-green-800 mb-2">
            User Auth Result ✓
          </h3>
          <pre className="text-sm bg-white p-3 rounded overflow-auto">
            {JSON.stringify(testResult, null, 2)}
          </pre>
        </div>
      )}

      {adminTestResult && (
        <div
          className={`border rounded p-4 ${
            adminTestResult.error
              ? "bg-yellow-50 border-yellow-200"
              : "bg-green-50 border-green-200"
          }`}
        >
          <h3
            className={`font-semibold mb-2 ${
              adminTestResult.error ? "text-yellow-800" : "text-green-800"
            }`}
          >
            Admin Auth Result {adminTestResult.error ? "⚠️" : "✓"}
          </h3>
          <pre className="text-sm bg-white p-3 rounded overflow-auto">
            {JSON.stringify(adminTestResult, null, 2)}
          </pre>
          {adminTestResult.error && (
            <p className="text-sm text-yellow-700 mt-2">
              This is expected if you're not signed in with an admin email
              (hamadatutors@gmail.com or meaganprice@student.fullsail.edu)
            </p>
          )}
        </div>
      )}

      <div className="mt-8 border-t pt-8">
        <h2 className="text-xl font-bold mb-4">
          Phase 1 Verification Checklist
        </h2>
        <ul className="space-y-2 text-sm">
          <li className={testResult ? "text-green-600" : "text-gray-600"}>
            {testResult ? "✓" : "○"} Frontend Clerk authentication works
          </li>
          <li className={testResult ? "text-green-600" : "text-gray-600"}>
            {testResult ? "✓" : "○"} Backend JWT verification works
          </li>
          <li className={testResult ? "text-green-600" : "text-gray-600"}>
            {testResult ? "✓" : "○"} User record created in database
          </li>
          <li
            className={
              adminTestResult && !adminTestResult.error
                ? "text-green-600"
                : "text-gray-600"
            }
          >
            {adminTestResult && !adminTestResult.error ? "✓" : "○"} Admin role
            checking works
          </li>
        </ul>
      </div>
    </div>
  );
}
