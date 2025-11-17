package com.cloudstorage.tests;

import com.cloudstorage.config.TestConfig;
import com.cloudstorage.dto.FileMetadataDto;
import com.cloudstorage.dto.TieringRunResponseDto;
import com.fasterxml.jackson.databind.ObjectMapper;

import io.restassured.RestAssured;
import io.restassured.http.ContentType;
import io.restassured.path.json.JsonPath;
import io.restassured.response.Response;

import java.io.File;
import java.io.IOException;
import java.io.OutputStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import org.testng.SkipException;
import org.testng.annotations.AfterMethod;
import org.testng.annotations.Test;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.anyOf;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.is;
import static org.hamcrest.Matchers.not;
import static org.hamcrest.Matchers.notNullValue;

/**
 * Simple end-to-end happy-path scenarios for the storage service.
 */
class FileWorkflowTest extends BaseApiTest {

    private final List<String> createdFileIds = new CopyOnWriteArrayList<>();
    private final List<Path> tempFiles = new ArrayList<>();

    Path filePath =Path.of("/Users/swati/Downloads/All_10_onwards_marks_cards_compressed.pdf");
    @Test
    public void testFileUpload() {
    	//HashMap<String , String> map = new HashMap<String, String>();
    	//map.put("tier", "COLD");
    	RestAssured.baseURI = "http://localhost:8988";
    	Response response = RestAssured.given()
    	.when()
    	.contentType(ContentType.MULTIPART)
    	.multiPart("file", filePath.toFile())
    	.post("/files")
    	.then().log().all()
    	.statusCode(201)
    	.extract()
    	.response();
    	System.out.println("Response is " + response.toString());
    	
    	String fileID = response.jsonPath().get("file_id");
    	
    	Response getResp = RestAssured.given()
    	.when()
    	.contentType(ContentType.MULTIPART)
    	.get("/files/"+fileID)
    	.then()
    	.statusCode(200)
    	.extract()
    	.response();
    	
    	System.out.println("Get Response is " +getResp.toString());
    	
    	
    }
    
    @AfterMethod(alwaysRun = true)
    void tearDown() {
        for (String fileId : createdFileIds) {
            givenBase()
                    .delete("/files/{fileId}", fileId)
                    .then()
                    .statusCode(anyOf(is(204), is(404)));
        }
        createdFileIds.clear();

        for (Path tempFile : tempFiles) {
            try {
                Files.deleteIfExists(tempFile);
            } catch (IOException ignored) {
                // best effort cleanup
            }
        }
        tempFiles.clear();
    }

    @Test(description = "Upload -> metadata -> delete happy path")
    void uploadAndInspectMetadata() {
        Path sample = resolveSample();

        FileMetadataDto uploaded = uploadFile(sample);
        createdFileIds.add(uploaded.getFileId());

        assertThat(uploaded.getTier(), equalTo("HOT"));
        assertThat(uploaded.getEtag(), notNullValue());

        FileMetadataDto metadata = fetchMetadata(uploaded.getFileId());

        assertThat(metadata.getFilename(), equalTo(uploaded.getFilename()));
        assertThat(metadata.getSize(), equalTo(uploaded.getSize()));
    }

    @Test(description = "Tiering moves stale HOT file to WARM")
    void tieringMovesHotToWarm() {
        Path sample = resolveSample();

        String fileId = uploadFile(sample).getFileId();
        createdFileIds.add(fileId);

        updateLastAccessed(fileId, 40);

        TieringRunResponseDto tieringResponse = runTieringJob();
        assertThat(tieringResponse.getStatus(), equalTo("success"));

        FileMetadataDto metadata = fetchMetadata(fileId);

        assertThat(metadata.getTier(), is("WARM"));
    }

    @Test(description = "Priority files never leave HOT even after tiering")
    void priorityFileStaysHotAfterTiering() {
        Path priorityFile = duplicateSample("sample_PRIORITY_", ".bin");
        String fileId = uploadFile(priorityFile).getFileId();
        createdFileIds.add(fileId);

        updateLastAccessed(fileId, 90);
        runTieringJob();

        FileMetadataDto metadata = fetchMetadata(fileId);
        assertThat(metadata.getTier(), equalTo("HOT"));
    }

    @Test(description = "Legal document remains in WARM tier for extended dormancy")
    void legalDocumentRetainsWarmTier() {
        Path legalFile = duplicateSample("LEGAL_case_", ".bin");
        String fileId = uploadFile(legalFile).getFileId();
        createdFileIds.add(fileId);

        updateLastAccessed(fileId, 40);
        runTieringJob();
        FileMetadataDto afterFirstTiering = fetchMetadata(fileId);
        assertThat(afterFirstTiering.getTier(), equalTo("WARM"));

        updateLastAccessed(fileId, 150);
        runTieringJob();
        FileMetadataDto afterSecondTiering = fetchMetadata(fileId);
        assertThat(afterSecondTiering.getTier(), equalTo("WARM"));
    }

    @Test(description = "Stats endpoint reflects create/delete lifecycle")
    void statsEndpointReflectsCreateAndDelete() {
        int initialTotal = givenBase()
                .get("/admin/stats")
                .then()
                .statusCode(200)
                .extract()
                .path("total_files");

        String fileId = uploadFile(resolveSample()).getFileId();
        createdFileIds.add(fileId);

        int afterUpload = givenBase()
                .get("/admin/stats")
                .then()
                .statusCode(200)
                .extract()
                .path("total_files");
        assertThat(afterUpload, equalTo(initialTotal + 1));

        givenBase()
                .delete("/files/{fileId}", fileId)
                .then()
                .statusCode(204);
        createdFileIds.remove(fileId);

        int afterDelete = givenBase()
                .get("/admin/stats")
                .then()
                .statusCode(200)
                .extract()
                .path("total_files");
        assertThat(afterDelete, equalTo(initialTotal));
    }

    @Test(description = "Downloading a file refreshes the last_accessed timestamp")
    void downloadRefreshesLastAccessed() throws InterruptedException {
        String fileId = uploadFile(resolveSample()).getFileId();
        createdFileIds.add(fileId);

        FileMetadataDto beforeDownload = fetchMetadata(fileId);

        // ensure at least millisecond gap so timestamp changes
        Thread.sleep(25);

        givenBase()
                .get("/files/{fileId}", fileId)
                .then()
                .statusCode(200);

        FileMetadataDto afterDownload = fetchMetadata(fileId);
        assertThat(afterDownload.getLastAccessed(), not(equalTo(beforeDownload.getLastAccessed())));
    }

    @Test(description = "Parallel uploads succeed and yield unique IDs")
    void concurrentUploadsProduceUniqueIds() throws Exception {
        ExecutorService executor = Executors.newFixedThreadPool(2);
        try {
            List<Future<String>> futures = executor.invokeAll(List.of(
                    () -> {
                        String fileId = uploadFile(resolveSample()).getFileId();
                        createdFileIds.add(fileId);
                        return fileId;
                    },
                    () -> {
                        String fileId = uploadFile(resolveSample()).getFileId();
                        createdFileIds.add(fileId);
                        return fileId;
                    }
            ));

            String first = futures.get(0).get();
            String second = futures.get(1).get();
            assertThat("File ID's Are Same",first, not(equalTo(second)));
        } finally {
            executor.shutdownNow();
        }
    }

    @Test(description = "Uploading files smaller than 1MB fails fast")
    void uploadBelowMinimumSizeFails() {
        Path tinyFile = createFileWithSize(512 * 1024, "tiny-upload");

        givenBase()
                .contentType(ContentType.MULTIPART)
                .multiPart("file", tinyFile.toFile())
                .post("/files")
                .then()
                .statusCode(400)
                .body("detail", equalTo("File size must be at least 1MB"));
    }

    @Test(description = "Downloading an unknown file returns 404")
    void downloadUnknownFileFails() {
        givenBase()
                .get("/files/{fileId}", "missing-file-id")
                .then()
                .statusCode(404)
                .body("detail", equalTo("File not found"));
    }

    @Test(description = "Deleting an unknown file returns 404")
    void deleteUnknownFileFails() {
        givenBase()
                .delete("/files/{fileId}", "missing-file-id")
                .then()
                .statusCode(404)
                .body("detail", equalTo("File not found"));
    }

    @Test(description = "Updating last accessed for unknown file returns 404")
    void updateLastAccessedUnknownFileFails() {
        givenBase()
                .contentType(ContentType.JSON)
                .body(Map.of("days_ago", 5))
                .post("/admin/files/{fileId}/update-last-accessed", "missing-file-id")
                .then()
                .statusCode(404)
                .body("detail", equalTo("File not found"));
    }

    @Test(description = "Metadata fetch fails once a file is deleted")
    void metadataAfterDeleteReturns404() {
        String fileId = uploadFile(resolveSample()).getFileId();
        createdFileIds.add(fileId);

        givenBase()
                .delete("/files/{fileId}", fileId)
                .then()
                .statusCode(204);
        createdFileIds.remove(fileId);

        givenBase()
                .get("/files/{fileId}/metadata", fileId)
                .then()
                .statusCode(404)
                .body("detail", equalTo("File not found"));
    }

    private Path resolveSample() {
        Path sample = Path.of(TestConfig.getSampleFilePath()).toAbsolutePath().normalize();
        if (!Files.exists(sample)) {
            throw new SkipException("Provide a sample binary file at " + sample + " before running this test");
        }
        return sample;
    }

    private FileMetadataDto uploadFile(Path file) {
        return givenBase()
                .contentType(ContentType.MULTIPART)
                .multiPart("file", file.toFile())
                .post("/files")
                .then()
                .statusCode(201)
                .extract()
                .as(FileMetadataDto.class);
    }

    private FileMetadataDto fetchMetadata(String fileId) {
        return givenBase()
                .get("/files/{fileId}/metadata", fileId)
                .then()
                .statusCode(200)
                .extract()
                .as(FileMetadataDto.class);
    }

    private void updateLastAccessed(String fileId, int daysAgo) {
        givenBase()
                .contentType(ContentType.JSON)
                .body(Map.of("days_ago", daysAgo))
                .post("/admin/files/{fileId}/update-last-accessed", fileId)
                .then()
                .statusCode(200);
    }

    private TieringRunResponseDto runTieringJob() {
        return givenBase()
                .post("/admin/tiering/run")
                .then()
                .statusCode(200)
                .extract()
                .as(TieringRunResponseDto.class);
    }

    private Path duplicateSample(String prefix, String suffix) {
        try {
            Path tempFile = Files.createTempFile(prefix, suffix);
            Files.copy(resolveSample(), tempFile, StandardCopyOption.REPLACE_EXISTING);
            tempFiles.add(tempFile);
            return tempFile;
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private Path createFileWithSize(long sizeBytes, String prefix) {
        try {
            Path tempFile = Files.createTempFile(prefix, ".bin");
            byte[] buffer = new byte[8192];
            long remaining = sizeBytes;
            try (OutputStream out = Files.newOutputStream(tempFile)) {
                while (remaining > 0) {
                    int chunk = (int) Math.min(buffer.length, remaining);
                    out.write(buffer, 0, chunk);
                    remaining -= chunk;
                }
            }
            tempFiles.add(tempFile);
            return tempFile;
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
