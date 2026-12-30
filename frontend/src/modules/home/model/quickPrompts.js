import { FileText, ListChecks, Search, WandSparkles } from '@lucide/vue'

/** 首页与对话空态共用的快捷任务。 */
export const QUICK_PROMPTS = [
  {
    label: '梳理本周进展',
    description: '提炼成果与待跟进事项',
    prompt: '帮我梳理本周的工作进展，提炼关键成果和待跟进事项。',
    icon: ListChecks
  },
  {
    label: '总结长文档',
    description: '输出核心结论与关键数据',
    prompt: '帮我总结这份文档的核心结论和关键数据，输出结构化要点。',
    icon: FileText
  },
  {
    label: '查知识库资料',
    description: '查找制度资料并标注依据',
    prompt: '帮我从知识库中查找相关制度与资料，并标注依据。',
    icon: Search
  },
  {
    label: '拆解项目计划',
    description: '生成可执行计划与里程碑',
    prompt: '帮我把这个目标拆解成可执行的项目计划和里程碑。',
    icon: WandSparkles
  }
]