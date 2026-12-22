package com.sahl.runtime;

/** إعدادات أمان مولّدة من sahl.json (security.certificate_pinning):
 *  كل صف {host, "sha256/<base64>"} بصمة مفتاح عام مثبتة. */
public final class SahlSecurityConfig {
    public static final String[][] PINS = {};
    private SahlSecurityConfig() {}
}
