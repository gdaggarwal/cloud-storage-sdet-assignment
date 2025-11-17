package com.cloudstorage.tests;

import io.restassured.http.ContentType;
import org.testng.annotations.Test;

import static org.hamcrest.Matchers.equalTo;

class FileNegativeTest extends BaseApiTest {

    @Test(description = "Metadata fetch for unknown id returns 404")
    void metadataUnknown() {
        givenBase()
                .accept(ContentType.JSON)
                .get("/files/{fileId}/metadata", "non-existent-id")
                .then().log().all()
                .statusCode(404)
                .body("detail", equalTo("File not found"));
    }
}
