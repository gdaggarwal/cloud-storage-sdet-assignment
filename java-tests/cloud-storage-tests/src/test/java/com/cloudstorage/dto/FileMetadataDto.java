package com.cloudstorage.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
@JsonIgnoreProperties(ignoreUnknown = true)
public class FileMetadataDto {

    @JsonProperty("file_id")
    private String fileId;

    private String filename;
    private long size;
    private String tier;

    @JsonProperty("created_at")
    private String createdAt;

    @JsonProperty("last_accessed")
    private String lastAccessed;

    @JsonProperty("content_type")
    private String contentType;

    private String etag;
}
