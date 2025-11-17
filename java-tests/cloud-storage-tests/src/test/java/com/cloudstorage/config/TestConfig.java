package com.cloudstorage.config;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

/**
 * Minimal config helper: pull values from system properties, then properties file, else defaults.
 */
public final class TestConfig {

    private static final String DEFAULT_BASE_URL = "http://127.0.0.1:8988";
    private static final String DEFAULT_SAMPLE_FILE = "../test-fixtures/sample-5mb.bin";
    private static final Properties PROPERTIES = new Properties();

    static {
        try (InputStream stream = TestConfig.class.getClassLoader().getResourceAsStream("test-config.properties")) {
            if (stream != null) {
                PROPERTIES.load(stream);
            }
        } catch (IOException ignored) {
            // fall back to defaults
        }
    }

    private TestConfig() {}

    public static String getBaseUrl() {
        return System.getProperty("baseUrl",
                PROPERTIES.getProperty("baseUrl", DEFAULT_BASE_URL));
    }

    public static String getSampleFilePath() {
        return System.getProperty("sampleFile",
                PROPERTIES.getProperty("sampleFile", DEFAULT_SAMPLE_FILE));
    }
}
