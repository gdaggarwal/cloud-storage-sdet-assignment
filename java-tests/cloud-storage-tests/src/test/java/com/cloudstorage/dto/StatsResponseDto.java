package com.cloudstorage.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.Map;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class StatsResponseDto {
    @JsonProperty("total_files")
    private int totalFiles;

    @JsonProperty("total_size")
    private long totalSize;

    @JsonProperty("tiers")
    private Map<String, TierStatsDto> tiers;
}
