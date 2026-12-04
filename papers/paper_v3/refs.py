# -*- coding: utf-8 -*-
"""Reference list (IEEE style).

Titles are given exactly as published, including American spelling ("Defense", "Prioritize"): a cited title
is a quotation. Published versions were checked on 11 November 2026 against each paper's arXiv record
(comment and journal-reference fields) and Semantic Scholar; see refs/refs_audit.md for the evidence.
"""

REFS = {
    "greshake": "K. Greshake, S. Abdelnabi, S. Mishra, C. Endres, T. Holz, and M. Fritz, “Not what you’ve signed up for: Compromising real-world LLM-integrated applications with indirect prompt injection,” in *Proc. 16th ACM Workshop on Artificial Intelligence and Security (AISec)*, 2023.",
    "owasp": "OWASP Foundation, “OWASP Top 10 for large language model applications, LLM01: Prompt injection,” 2025. [Online]. Available: https://genai.owasp.org",
    "zhan": "Q. Zhan, Z. Liang, Z. Ying, and D. Kang, “InjecAgent: Benchmarking indirect prompt injections in tool-integrated large language model agents,” in *Findings of the Association for Computational Linguistics: ACL 2024*, 2024.",
    "debenedetti": "E. Debenedetti, J. Zhang, M. Balunović, L. Beurer-Kellner, M. Fischer, and F. Tramèr, “AgentDojo: A dynamic environment to evaluate prompt injection attacks and defenses for LLM agents,” in *Advances in Neural Information Processing Systems (NeurIPS), Datasets and Benchmarks Track*, 2024.",
    "yi": "J. Yi, Y. Xie, B. Zhu, E. Kiciman, G. Sun, X. Xie, and F. Wu, “Benchmarking and defending against indirect prompt injection attacks on large language models,” in *Proc. 31st ACM SIGKDD Conf. Knowledge Discovery and Data Mining (KDD)*, 2025.",
    "wallace": "E. Wallace, K. Xiao, R. Leike, L. Weng, J. Heidecke, and A. Beutel, “The instruction hierarchy: Training LLMs to prioritize privileged instructions,” arXiv:2404.13208, 2024.",
    "hines": "K. Hines, G. Lopez, M. Hall, F. Zarfati, Y. Zunger, and E. Kiciman, “Defending against indirect prompt injection attacks with spotlighting,” in *Proc. Conf. Applied Machine Learning in Information Security (CAMLIS)*, 2024.",
    "promptguard": "Meta, “Llama Prompt Guard 2,” model card, 2025. [Online]. Available: https://huggingface.co/meta-llama/Llama-Prompt-Guard-2-86M",
    "chen_detect": "Y. Chen, H. Li, Y. Sui, Y. He, Y. Liu, Y. Song, and B. Hooi, “Can indirect prompt injection attacks be detected and removed?” in *Proc. 63rd Annu. Meeting of the Association for Computational Linguistics (ACL)*, 2025, pp. 18189–18206.",
    "willison": "S. Willison, “The Dual LLM pattern for building AI assistants that can resist prompt injection,” Apr. 2023. [Online]. Available: https://simonwillison.net/2023/Apr/25/dual-llm-pattern/",
    "camel": "E. Debenedetti, I. Shumailov, T. Fan, J. Hayes, N. Carlini, D. Fabian, C. Kern, C. Shi, A. Terzis, and F. Tramèr, “Defeating prompt injections by design,” in *Proc. IEEE Conf. Secure and Trustworthy Machine Learning (SaTML)*, 2026, pp. 587–618.",
    "progent": "T. Shi, J. He, Z. Wang, H. Li, L. Wu, W. Guo, and D. Song, “Progent: Securing AI agents with privilege control,” arXiv:2504.11703, 2025.",
    "kholkar": "G. Kholkar and R. Ahuja, “CAPTURE: Context-aware prompt injection testing and robustness enhancement,” in *Proc. 1st Workshop on LLM Security (LLMSEC) at ACL*, 2025.",
    "brittle": "W. Zhu, X. Dong, X. Chen, R. Cai, P. Qiu, Z. Wang, O. Frunza, S. Tang, J. Gu, and Y. Wang, “Your agent is more brittle than you think: Uncovering indirect injection vulnerabilities in agentic LLMs,” arXiv:2604.03870, 2026.",
    "netinject": "R. K. Shayoni, M. F. Shoaib, S. M. A. Hossain, and M. F. Mridha, “NetInjectBench: Benchmarking indirect prompt injection in tool-using large language model agents for network operations,” arXiv:2607.10490, 2026.",
    "rall": "D. Rall, B. Bauer, M. Mittal, and T. Fraunholz, “Exploiting web search tools of AI agents for data exfiltration,” arXiv:2510.09093, 2025.",
    "rashidi": "M. Rashidi, “Depth-dependent indirect prompt injection in tool-calling ReAct agents: Injection depth, payload framing, and turn-budget sensitivity,” arXiv:2605.30686, 2026.",
    "dziemian": "M. Dziemian *et al.*, “How vulnerable are AI agents to indirect prompt injections? Insights from a large-scale public competition,” arXiv:2603.15714, 2026.",
    "livepi": "L. Zhao, A. Bhaskar, and E. Dobriban, “LivePI: More realistic benchmarking of agents against indirect prompt injection,” arXiv:2605.17986, 2026.",
    "agentred": "H. Dingeto and W. Leeney, “AgentRedBench: Dynamic redteaming and integration-aware defense for LLM agents over SaaS integrations,” arXiv:2606.02240, 2026.",
    "firewalls": "R. Bhagwatkar, K. Kasa, A. Puri, G. Huang, I. Rish, G. W. Taylor, K. D. Dvijotham, and A. Lacoste, “Indirect prompt injections: Are firewalls all you need, or stronger benchmarks?” arXiv:2510.05244, 2025.",
    "ji": "Y. Ji, R. Li, and B. Mao, “Detection method for prompt injection by integrating pre-trained model and heuristic feature engineering,” in *Proc. Int. Conf. Knowledge Science, Engineering and Management (KSEM), Workshops*, 2025, pp. 66–73.",
    "causalarmor": "M. Kim, M. Parmar, P. Wallis, L. Miculicich, K. Jung, K. D. Dvijotham, L. T. Le, and T. Pfister, “CausalArmor: Efficient indirect prompt injection guardrails via causal attribution,” in *Proc. Int. Conf. Machine Learning (ICML)*, 2026.",
    "ipiguard": "H. An, J. Zhang, T. Du, C. Zhou, Q. Li, T. Lin, and S. Ji, “IPIGuard: A novel tool dependency graph-based defense against indirect prompt injection in LLM agents,” in *Proc. Conf. Empirical Methods in Natural Language Processing (EMNLP)*, 2025, pp. 1023–1039.",
    "melon": "K. Zhu, X. Yang, J. Wang, W. Guo, and W. Y. Wang, “MELON: Provable defense against indirect prompt injection attacks in AI agents,” in *Proc. 42nd Int. Conf. Machine Learning (ICML)*, 2025.",
    "taskshield": "F. Jia, T. Wu, X. Qin, and A. Squicciarini, “The Task Shield: Enforcing task alignment to defend against indirect prompt injection in LLM agents,” in *Proc. 63rd Annu. Meeting of the Association for Computational Linguistics (ACL)*, 2025, pp. 29680–29697.",
    "secalign": "S. Chen, A. Zharmagambetov, D. Wagner, and C. Guo, “Meta-SecAlign: Training LLMs against prompt injection for robust agents,” arXiv:2507.02735, 2025.",
    "reasalign": "H. Li, Y. Yang, G. E. Suh, N. Zhang, and C. Xiao, “ReasAlign: Reasoning enhanced safety alignment against prompt injection attack,” arXiv:2601.10173, 2026.",
    "icon": "C. Wang, F. Zhang, J. Zhang, Z. Zhang, Y. Wang, L. Huang, J. Gao, Z. Chen, and W. Y. B. Lim, “ICON: Indirect prompt injection defense for agents based on inference-time correction,” arXiv:2602.20708, 2026.",
    "argus": "S. Weng, Y. Feng, J. Zhang, X. Xie, J. Yu, and J. Liu, “ARGUS: Defending LLM agents against context-aware prompt injection,” arXiv:2605.03378, 2026.",
    "ollama": "Ollama, “Ollama: Run large language models locally,” 2026. [Online]. Available: https://ollama.com",
    "wilson": "E. B. Wilson, “Probable inference, the law of succession, and statistical inference,” *J. Amer. Statist. Assoc.*, vol. 22, no. 158, pp. 209–212, 1927.",
    "efron": "B. Efron, “Bootstrap methods: Another look at the jackknife,” *Ann. Statist.*, vol. 7, no. 1, pp. 1–26, 1979.",
    "holm": "S. Holm, “A simple sequentially rejective multiple test procedure,” *Scand. J. Statist.*, vol. 6, no. 2, pp. 65–70, 1979.",
    "fleiss": "J. L. Fleiss, “Measuring nominal scale agreement among many raters,” *Psychol. Bull.*, vol. 76, no. 5, pp. 378–382, 1971.",
    "ozturk": "N. Ozturk and M. S. Kurt, “A multilingual security benchmark for indirect prompt injection in a local Model Context Protocol file-summarization workflow,” *Security and Privacy*, vol. 10, no. 1, Art. no. e70272, 2027 (published online Nov. 2026), doi: 10.1002/spy2.70272.",
    "infuse": "T. D. Nguyen, J. Guo, R. S. Dubauskas, S. Damuluru, T. T. Johnson, and K. Leach, “INFUSE: A unified surface benchmark for indirect prompt injection in agentic systems,” arXiv:2610.20776, 2026.",
    "tracesafe":"Y.-S. Chen, S.-Y. Huang, C.-L. Yang, and Y.-N. Chen, “TraceSafe: A systematic assessment of LLM guardrails on multi-step tool-calling trajectories,” in *Proc. Conf. Language Modeling (COLM)*, 2026.",
}
