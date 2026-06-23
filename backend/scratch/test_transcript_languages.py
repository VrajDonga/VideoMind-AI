from youtube_transcript_api import YouTubeTranscriptApi

def test_fetch(video_id):
    try:
        print(f"--- Listing transcripts for {video_id} ---")
        transcript_list = YouTubeTranscriptApi().list(video_id)
        
        # Print all available transcripts
        for t in transcript_list:
            print(f"Language: {t.language}, Code: {t.language_code}, Is Generated: {t.is_generated}, Is Translatable: {t.is_translatable}")
            
        # Try to find English
        try:
            t_en = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
            print(f"Found English transcript: manual/generated={not t_en.is_generated}")
            data = t_en.fetch()
            print("Length:", len(" ".join([item.text for item in data])))
            return
        except Exception as e:
            print("No English transcript found:", e)
            
        # Try to find any transcript and translate to English
        for t in transcript_list:
            if t.is_translatable:
                print(f"Translating {t.language_code} to en...")
                t_translated = t.translate('en')
                data = t_translated.fetch()
                print("Translated Length:", len(" ".join([item.text for item in data])))
                return
                
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    # Test with TCS NQT video: 03EEJjfkfhA
    test_fetch('03EEJjfkfhA')
