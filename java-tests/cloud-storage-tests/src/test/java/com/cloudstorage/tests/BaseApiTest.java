package com.cloudstorage.tests;

import com.cloudstorage.config.TestConfig;
import io.restassured.RestAssured;
import io.restassured.http.ContentType;
import io.restassured.specification.RequestSpecification;
import org.testng.annotations.BeforeClass;

/**
 * Shared Rest Assured setup so each test stays tiny.
 */
public abstract class BaseApiTest {

    @BeforeClass(alwaysRun = true)
    public void configureRestAssured() {
        RestAssured.baseURI = TestConfig.getBaseUrl();
    }

    protected RequestSpecification givenBase() {
        return RestAssured.given();
    }
}
