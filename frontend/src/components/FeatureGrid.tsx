import React from 'react';
import { 
  Video, 
  MessageSquare, 
  Sparkles, 
  FileText, 
  Search, 
  PlayCircle 
} from 'lucide-react';

interface FeatureItem {
  icon: React.ReactNode;
  label: string;
}

export const FeatureGrid: React.FC = () => {
  const features: FeatureItem[] = [
    {
      icon: <Video className="w-4 h-4 text-primary" />,
      label: 'Video Intelligence'
    },
    {
      icon: <MessageSquare className="w-4 h-4 text-primary" />,
      label: 'Chat With Any Video'
    },
    {
      icon: <Sparkles className="w-4 h-4 text-primary" />,
      label: 'AI Insights'
    },
    {
      icon: <FileText className="w-4 h-4 text-primary" />,
      label: 'Report Generation'
    },
    {
      icon: <Search className="w-4 h-4 text-primary" />,
      label: 'Knowledge Discovery'
    },
    {
      icon: <PlayCircle className="w-4 h-4 text-primary" />,
      label: 'Timestamp Recall'
    }
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 gap-3 w-full max-w-xl select-none">
      {features.map((feature, index) => (
        <div
          key={index}
          className="glass-card-feature flex items-center gap-2.5 px-4 py-3 rounded-full text-[13px] font-medium text-custom-lightText dark:text-custom-darkText"
        >
          <div className="flex-shrink-0">
            {feature.icon}
          </div>
          <span className="truncate">{feature.label}</span>
        </div>
      ))}
    </div>
  );
};
