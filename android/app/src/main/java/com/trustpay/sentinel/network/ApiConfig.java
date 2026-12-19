package com.trustpay.sentinel.network;

import java.net.URI;

public final class ApiConfig {
    private ApiConfig() {}

    public static String origin(String value, boolean debug) {
        URI uri = URI.create(value.trim());
        String host = uri.getHost();
        if (host == null || uri.getUserInfo() != null || uri.getQuery() != null ||
                uri.getFragment() != null || !uri.getPath().matches("/?") ||
                uri.getPort() == 0 || uri.getPort() > 65535 || uri.getAuthority().endsWith(":"))
            throw new IllegalArgumentException();
        if (!"https".equals(uri.getScheme()) &&
                !(debug && "http".equals(uri.getScheme()) && privateAddress(host)))
            throw new IllegalArgumentException();
        if (host.matches("[0-9.]+") && !ipv4(host)) throw new IllegalArgumentException();
        return uri.getScheme() + "://" + uri.getRawAuthority();
    }

    private static boolean ipv4(String host) {
        String[] parts = host.split("\\.", -1);
        if (parts.length != 4) return false;
        for (String part : parts)
            if (!part.matches("0|[1-9][0-9]{0,2}") || Integer.parseInt(part) > 255) return false;
        return true;
    }

    private static boolean privateAddress(String host) {
        return ipv4(host) && (host.equals("127.0.0.1") || host.startsWith("10.") ||
                host.startsWith("192.168.") || host.matches("172\\.(1[6-9]|2\\d|3[01])\\..+"));
    }
}
