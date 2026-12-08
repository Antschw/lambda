package fr.antschw.llmproxy.routing;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.Test;

class ReasoningModelsTest {

  @Test
  void firstMatchingPatternWinsAndEffortsAreSorted() {
    Map<String, List<String>> efforts = new LinkedHashMap<>();
    efforts.put("*inkling-2-mini*", List.of("high", "none", "Low", "high"));
    efforts.put("*inkling*", List.of("max"));
    ReasoningModels reasoning = new ReasoningModels(efforts);

    assertThat(reasoning.effortsFor("thinkingmachines/Inkling-2-Mini"))
        .contains(List.of("none", "low", "high"));
    assertThat(reasoning.effortsFor("inkling-2-small")).contains(List.of("max"));
    assertThat(reasoning.effortsFor("mistral-medium")).isEmpty();
    assertThat(reasoning.effortsFor(null)).isEmpty();
  }

  @Test
  void picksTheClosestAcceptedEffort() {
    List<String> accepted = List.of("minimal", "low", "medium", "high", "max");

    assertThat(ReasoningModels.closest("medium", accepted)).contains("medium");
    assertThat(ReasoningModels.closest("none", accepted)).contains("minimal");
    assertThat(ReasoningModels.closest("XHIGH", accepted)).contains("max");
    assertThat(ReasoningModels.closest("medium", List.of("low", "high"))).contains("high");
    assertThat(ReasoningModels.closest("turbo", accepted)).isEmpty();
  }

  @Test
  void rejectsUnknownOrMissingEfforts() {
    assertThatThrownBy(() -> new ReasoningModels(Map.of("m", List.of("turbo"))))
        .isInstanceOf(IllegalArgumentException.class)
        .hasMessageContaining("unknown effort 'turbo'");
    assertThatThrownBy(() -> new ReasoningModels(Map.of("m", List.of())))
        .isInstanceOf(IllegalArgumentException.class)
        .hasMessageContaining("no effort listed");
  }
}
