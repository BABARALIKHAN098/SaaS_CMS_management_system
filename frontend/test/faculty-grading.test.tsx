import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { AssignmentForm, MarksGrid } from "../app/faculty/coursework";

vi.mock("next/navigation",()=>({useRouter:()=>({push:vi.fn()})}));
vi.mock("../app/faculty/shared",()=>({FacultyData:()=>null}));
afterEach(()=>{cleanup();vi.restoreAllMocks()});

const student={registration_number:"EX-001",name:"Sample",enrollment_id:"enrol",
  status:"submitted" as const,submission_id:"submission",submitted_at:null,marks:null,feedback:null,
  version:null,published:false,absent:false};
const base={items:[student],read_only:false,review_open:true};
const assessment={id:"exam",name:"Test",offering_id:"course",category:"Quiz",total_marks:"10",weight:"100",published:false,entered:0};

it("shows a draft form with a positive marks requirement",()=>{
  render(<AssignmentForm courses={[{offering_id:"course",code:"CS",title:"Science",section:"A",
    room:null,credit_hours:3,enrolled_count:1,term_name:"Spring"}]}/>);
  expect(screen.getByLabelText("Title")).toBeRequired();
  expect(screen.getByLabelText("Total marks")).toHaveAttribute("min",".01");
  expect(screen.getByText("Save draft")).toBeEnabled();
});

it("only enables linked absences for eligible non-submitters",()=>{
  const items=[
    {...student,can_mark_absent:false},
    {...student,enrollment_id:"missing",registration_number:"EX-002",submission_id:null,can_mark_absent:true},
  ];
  render(<MarksGrid data={{...base,items,assessment,assignment_id:"work"}} path="assessments/test" reload={vi.fn()}/>);
  const boxes=screen.getAllByLabelText("Absent");
  expect(boxes[0]).toBeDisabled();
  expect(boxes[1]).toBeEnabled();
  fireEvent.click(boxes[1]);
  expect(screen.getByText("Save marks")).toBeEnabled();
});

it("validates marks, supports absence and warns about unsaved changes",()=>{
  render(<MarksGrid data={{...base,assessment}} path="assessments/test" reload={vi.fn()}/>);
  fireEvent.change(screen.getByLabelText("Marks for EX-001"),{target:{value:"11"}});
  expect(screen.getByRole("alert")).toHaveTextContent("0 to 10");
  expect(screen.getByText("Save marks")).toBeDisabled();
  fireEvent.click(screen.getByLabelText("Absent"));
  expect(screen.getByText("Save marks")).toBeEnabled();
  const event=new Event("beforeunload",{cancelable:true});
  window.dispatchEvent(event);
  expect(event.defaultPrevented).toBe(true);
});

it("requires confirmation for partial publication and allows individual feedback",()=>{
  const confirm=vi.spyOn(window,"confirm").mockReturnValue(false);
  const assignment={id:"work",title:"Research",course:"Course",offering_id:"course",status:"published" as const,
    starts_at:"",deadline_at:"",total_marks:"20",description:"",assignment_type:"quiz" as const,version:"",
    assessment_id:null,brief_available:false,submitted:1,graded:0,total_enrolled:1,read_only:false};
  render(<MarksGrid data={{...base,assignment}} path="assignments/test" reload={vi.fn()}/>);
  fireEvent.click(screen.getByText("Publish grades"));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining("ungraded"));
  fireEvent.change(screen.getByLabelText("Marks for EX-001"),{target:{value:"10.25"}});
  fireEvent.change(screen.getByLabelText("Feedback for EX-001"),{target:{value:"Well done"}});
  expect(screen.getByText("Save grade")).toBeEnabled();
  expect(screen.getByText("Publish grades")).toBeDisabled();
});
