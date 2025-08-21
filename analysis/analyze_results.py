import json
import os
from typing import Dict, List, Any
import pandas as pd

class ExtractionAnalyzer:
    def __init__(self, outputs_dir: str = '../data/outputs'):
        self.outputs_dir = outputs_dir
        self.required_fields = [
            'borrowers', 'loan_amount', 'recording_date', 'recording_location',
            'lender_name', 'lender_nmls_id', 'broker_name', 
            'loan_originator_name', 'loan_originator_nmls_id'
        ]
        
    def load_validated_results(self) -> Dict[str, Dict]:
        """Load all validated JSON files"""
        results = {}
        validated_files = [f for f in os.listdir(self.outputs_dir) 
                          if f.endswith('_validated.json')]
        
        for file in validated_files:
            doc_name = file.replace('_validated.json', '')
            try:
                with open(os.path.join(self.outputs_dir, file), 'r') as f:
                    results[doc_name] = json.load(f)
            except Exception as e:
                print(f"Error loading {file}: {e}")
        
        return results
    
    def analyze_field_completeness(self, results: Dict[str, Dict]) -> pd.DataFrame:
        """Analyze completeness of each required field across documents"""
        analysis_data = []
        
        for doc_name, data in results.items():
            row = {'document': doc_name}
            
            for field in self.required_fields:
                value = data.get(field)
                if value is None or value == "" or value == "null":
                    row[field] = "Missing"
                elif isinstance(value, str) and len(value.strip()) == 0:
                    row[field] = "Empty"
                else:
                    row[field] = "Extracted"
            
            analysis_data.append(row)
        
        return pd.DataFrame(analysis_data)
    
    def identify_ocr_issues(self, results: Dict[str, Dict]) -> List[Dict]:
        """Identify common OCR errors and formatting issues"""
        issues = []
        
        for doc_name, data in results.items():
            # Check borrower name formatting
            borrowers = data.get('borrowers', '')
            if borrowers:
                if '\n' in borrowers and 'and' not in borrowers.lower():
                    issues.append({
                        'document': doc_name,
                        'field': 'borrowers',
                        'issue': 'Formatting - newline instead of "and"',
                        'value': borrowers.replace('\n', ' | ')
                    })
                
                # Check for OCR spelling errors
                if 'ELIZASETH' in borrowers:
                    issues.append({
                        'document': doc_name,
                        'field': 'borrowers',
                        'issue': 'OCR Error - ELIZASETH should be ELIZABETH',
                        'value': borrowers
                    })
            
            # Check recording location spacing
            location = data.get('recording_location', '')
            if 'ALBANYCOUNTY' in location:
                issues.append({
                    'document': doc_name,
                    'field': 'recording_location',
                    'issue': 'Missing space - ALBANYCOUNTY',
                    'value': location
                })
        
        return issues
    
    def generate_accuracy_report(self) -> Dict[str, Any]:
        """Generate comprehensive accuracy report"""
        results = self.load_validated_results()
        completeness_df = self.analyze_field_completeness(results)
        issues = self.identify_ocr_issues(results)
        
        # Calculate success rates
        total_docs = len(results)
        field_success_rates = {}
        
        for field in self.required_fields:
            extracted_count = len(completeness_df[completeness_df[field] == "Extracted"])
            success_rate = (extracted_count / total_docs) * 100
            field_success_rates[field] = success_rate
        
        # Overall accuracy
        total_fields = total_docs * len(self.required_fields)
        total_extracted = (completeness_df == "Extracted").sum().sum()
        overall_accuracy = (total_extracted / total_fields) * 100
        
        return {
            'total_documents': total_docs,
            'overall_accuracy': overall_accuracy,
            'field_success_rates': field_success_rates,
            'completeness_matrix': completeness_df,
            'identified_issues': issues,
            'results_data': results
        }
    
    def print_summary(self):
        """Print analysis summary"""
        report = self.generate_accuracy_report()
        
        print("=== PDF DATA EXTRACTION ANALYSIS ===\n")
        print(f"Total Documents Processed: {report['total_documents']}")
        print(f"Overall Extraction Accuracy: {report['overall_accuracy']:.1f}%\n")
        
        print("Field-wise Success Rates:")
        for field, rate in report['field_success_rates'].items():
            status = "✅" if rate == 100.0 else "⚠️" if rate >= 75.0 else "❌"
            print(f"  {status} {field}: {rate:.1f}%")
        
        print(f"\nIdentified Issues ({len(report['identified_issues'])}):")
        for issue in report['identified_issues']:
            print(f"  • {issue['document']} - {issue['field']}: {issue['issue']}")
        
        return report

# Usage example
if __name__ == "__main__":
    analyzer = ExtractionAnalyzer()
    report = analyzer.print_summary()
    
    # Save detailed analysis
    with open('extraction_analysis_report.json', 'w') as f:
        # Convert DataFrame to dict for JSON serialization
        report_copy = report.copy()
        report_copy['completeness_matrix'] = report['completeness_matrix'].to_dict()
        json.dump(report_copy, f, indent=2)
    
    print(f"\nDetailed analysis saved to: extraction_analysis_report.json")