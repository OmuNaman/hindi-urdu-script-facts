import unittest
from punctuation_check.prepare import corrected

class PunctuationTests(unittest.TestCase):
    def row(self,q):return {'question':q,'text':'Q: '+q+'\nA. x\nAnswer:','content_span':[3,3+len(q)],'options':['x','y','z','w'],'answer_index':2}
    def test_only_terminal_character_changes(self):
        for q in ['poland ki rajdhani ____ hai।','hindustaan १२ tha।','x। y ____ hui।']:
            old=self.row(q);new=corrected(old)
            self.assertEqual(new['question'],q[:-1]+'.')
            self.assertEqual(old['text'].count('।')-new['text'].count('।'),1)
            for k in ['options','answer_index','content_span']:self.assertEqual(new[k],old[k])
    def test_reject_unknown_ending(self):
        with self.assertRaises(AssertionError):corrected(self.row('x hai.'))
    def test_urdu_terminal_character(self):
        row=self.row('x hai\u06d4');row['source_language']='ur'
        self.assertEqual(corrected(row)['question'],'x hai.')
    def test_reject_wrong_span(self):
        row=self.row('x hai।');row['content_span']=[0,3]
        with self.assertRaises(AssertionError):corrected(row)
if __name__=='__main__':unittest.main()
