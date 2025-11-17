package com.cloudstorage.tests;

import com.cloudstorage.dto.StatsResponseDto;
import org.testng.annotations.Test;

import static org.hamcrest.MatcherAssert.assertThat;
import static org.hamcrest.Matchers.greaterThanOrEqualTo;
import static org.hamcrest.Matchers.notNullValue;

class AdminApiTest extends BaseApiTest {

    @Test(description = "Stats endpoint returns tier breakdown")
    void statsResponds() {
        StatsResponseDto stats = givenBase()
                .get("/admin/stats")
                .then().log().all()
                .statusCode(200)
                .extract()
                .as(StatsResponseDto.class);

        assertThat(stats, notNullValue());
        assertThat(stats.getTiers().size(), greaterThanOrEqualTo(1));
    }
}
