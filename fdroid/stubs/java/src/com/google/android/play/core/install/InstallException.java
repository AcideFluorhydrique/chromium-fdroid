// Stub for F-Droid builds of Chromium: the API surface Chromium uses, implemented as
// "not available". Licensed under the same terms as this repository.
package com.google.android.play.core.install;

// Chromium 160+ checks a failed completeUpdate() for this type. The stubs never
// throw it: their Tasks fail with UnsupportedOperationException.
public class InstallException extends RuntimeException {
    private final int mErrorCode;

    public InstallException(int errorCode) {
        super("In-app update failed, error " + errorCode);
        mErrorCode = errorCode;
    }

    public int getErrorCode() {
        return mErrorCode;
    }
}
