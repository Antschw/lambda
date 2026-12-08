package fr.antschw.llmproxy.http;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.JsonNode;
import fr.antschw.llmproxy.routing.ReasoningModels;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import org.junit.jupiter.api.Test;

class TemplatesHandlerTest {

  private static final ReasoningModels REASONING =
      new ReasoningModels(Map.of("*inkling*", List.of("none", "low", "medium", "high", "max")));

  private static Map<String, Optional<Long>> models() {
    Map<String, Optional<Long>> models = new LinkedHashMap<>();
    models.put("inkling-2-mini", Optional.of(1_000_000L));
    models.put("mistral-small", Optional.empty());
    return models;
  }

  @Test
  void opencodeDeclaresOneVariantPerEffort() {
    JsonNode list =
        TemplatesHandler.opencode("http://h/v1", models(), REASONING)
            .path("provider")
            .path("llm-proxy")
            .path("models");

    JsonNode inkling = list.path("inkling-2-mini");
    assertThat(inkling.path("reasoning").asBoolean()).isTrue();
    assertThat(inkling.path("variants").properties())
        .extracting(Map.Entry::getKey)
        .containsExactly("none", "low", "medium", "high", "max");
    assertThat(inkling.path("variants").path("high").path("reasoningEffort").asText())
        .isEqualTo("high");
    assertThat(list.path("mistral-small").has("variants")).isFalse();
    assertThat(list.path("mistral-small").has("reasoning")).isFalse();
  }

  @Test
  void piMapsThinkingLevelsToAcceptedEfforts() {
    JsonNode list =
        TemplatesHandler.pi("http://h/v1", models(), REASONING)
            .path("providers")
            .path("llm-proxy")
            .path("models");

    JsonNode inkling = list.get(0);
    assertThat(inkling.path("reasoning").asBoolean()).isTrue();
    JsonNode levels = inkling.path("thinkingLevelMap");
    assertThat(levels.path("off").asText()).isEqualTo("none");
    assertThat(levels.get("minimal").isNull()).isTrue();
    assertThat(levels.path("high").asText()).isEqualTo("high");
    assertThat(levels.get("xhigh").isNull()).isTrue();
    assertThat(levels.path("max").asText()).isEqualTo("max");
    assertThat(inkling.path("compat").path("thinkingFormat").asText()).isEqualTo("openai");
    assertThat(list.get(1).has("thinkingLevelMap")).isFalse();
  }
}
